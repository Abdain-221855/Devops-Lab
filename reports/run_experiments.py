"""Reproducible experiments for the manuscript. One command:

    python reports/run_experiments.py            # full protocol (about 15-25 minutes on 4 cores)
    python reports/run_experiments.py --quick    # 3 splits, fewer bootstrap draws (smoke test only)

Writes JSON/CSV files to reports/results/. Every number in paper/main.tex comes from these files.
Decisions D1-D16 are documented in reports/decisions.md and were fixed before this script was run.

Stages
  1  reproduction of the baseline paper (in-sample protocol on all 129,880 rows) and the official partition
  2  reference baselines and model comparison on 10 identical stratified splits, learning curve, importance
  3  improvement experiment: paired comparison against the baseline model (M3) with the pre-set rule (D10)
  4  novel contribution: leave-one-group-out generalisation over four grouping variables (D14)
"""
from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.decomposition import PCA
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from airline_satisfaction.analysis import (  # noqa: E402
    CATEGORICAL_FEATURES,
    CONTINUOUS_FEATURES,
    ORDINAL_FEATURES,
    PREDICTOR_FEATURES,
    TOTAL_FEATURE,
    _make_preprocessor,
)

OUT = ROOT / "reports" / "results"
TARGET, POSITIVE = "satisfaction", "satisfied"
GROUP_VARS = ["Type of Travel", "Class", "Customer Type", "Gender"]
LC_FRACTIONS = [0.10, 0.25, 0.50, 0.75, 1.00]
MODELS = ["M0", "M1", "M2", "M3", "M4", "M5"]
NAMES = {
    "M0": "Majority class",
    "M1": "One-feature rule (Type of Travel)",
    "M2": "Logistic regression (22 predictors)",
    "M3": "Logistic regression + TOTAL (baseline covariates)",
    "M4": "PCA(10) + logistic regression",
    "M5": "Histogram gradient boosting",
}


def load() -> pd.DataFrame:
    frames = []
    for name in ("train.csv", "test.csv"):
        f = pd.read_csv(ROOT / "dataset" / name)
        f["source_file"] = name
        frames.append(f)
    df = pd.concat(frames, ignore_index=True)
    df = df.drop(columns=[c for c in ("Unnamed: 0", "id") if c in df.columns])
    df[TOTAL_FEATURE] = df[ORDINAL_FEATURES].sum(axis=1)
    return df


def make_model(code: str, seed: int, features: list[str] | None = None):
    feats = features if features is not None else PREDICTOR_FEATURES
    if code == "M0":
        return DummyClassifier(strategy="most_frequent")
    if code == "M2":
        return Pipeline([("prep", _make_preprocessor(feats)), ("clf", LogisticRegression(max_iter=1000))])
    if code == "M3":
        return Pipeline([("prep", _make_preprocessor(list(feats) + [TOTAL_FEATURE])), ("clf", LogisticRegression(max_iter=1000))])
    if code == "M4":
        return Pipeline([("prep", _make_preprocessor(feats)), ("pca", PCA(n_components=10, random_state=seed)), ("clf", LogisticRegression(max_iter=1000))])
    if code == "M5":
        return Pipeline([("prep", _make_preprocessor(feats)), ("clf", HistGradientBoostingClassifier(random_state=seed))])
    raise ValueError(code)


class RuleM1:
    """One-feature rule: predict the training majority label of the passenger's Type of Travel level."""

    def __init__(self, feature: str = "Type of Travel"):
        self.feature = feature

    def fit(self, x: pd.DataFrame, y: np.ndarray):
        self.global_rate_ = float(np.mean(y))
        self.rates_ = pd.Series(y).groupby(x[self.feature].to_numpy()).mean().to_dict()
        return self

    def predict_proba1(self, x: pd.DataFrame) -> np.ndarray:
        return x[self.feature].map(self.rates_).fillna(self.global_rate_).to_numpy(dtype=float)

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        return (self.predict_proba1(x) >= 0.5).astype(int)


def fit_predict(code: str, x_tr, y_tr, x_te, seed: int, features=None):
    """Fit one model; return (hard predictions, positive-class score, fit seconds)."""
    t0 = time.perf_counter()
    if code == "M1":
        m = RuleM1().fit(x_tr, y_tr)
        fit_s = time.perf_counter() - t0
        return m.predict(x_te), m.predict_proba1(x_te), fit_s, m
    m = make_model(code, seed, features)
    m.fit(x_tr, y_tr)
    fit_s = time.perf_counter() - t0
    if code == "M0":
        score = np.full(len(x_te), float(np.mean(y_tr)))
        return m.predict(x_te), score, fit_s, m
    return m.predict(x_te), m.predict_proba(x_te)[:, 1], fit_s, m


def metrics(y, pred, score) -> dict:
    out = {"accuracy": float(accuracy_score(y, pred)), "macro_f1": float(f1_score(y, pred, average="macro"))}
    out["roc_auc"] = float(roc_auc_score(y, score)) if len(np.unique(score)) > 1 else 0.5
    return out


def boot_ci(values: np.ndarray, rng: np.random.Generator, b: int) -> list[float]:
    n = len(values)
    means = np.empty(b)
    for i in range(b):
        means[i] = values[rng.integers(0, n, n)].mean()
    return [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))]


def save(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(obj, indent=1), encoding="utf-8")
    print("wrote", name, flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    n_splits = 3 if args.quick else 10
    boots = 100 if args.quick else 1000
    perm_repeats = 2 if args.quick else 5
    t_start = time.perf_counter()

    df = load()
    y_all = (df[TARGET] == POSITIVE).astype(int).to_numpy()
    X_all = df[PREDICTOR_FEATURES + [TOTAL_FEATURE]]
    n = len(df)
    env = {
        "rows": n, "positive_rate": float(y_all.mean()), "missing_arrival_delay": int(df["Arrival Delay in Minutes"].isna().sum()),
        "python": platform.python_version(), "sklearn": sklearn.__version__, "numpy": np.__version__, "pandas": pd.__version__,
        "cpu_count": __import__("os").cpu_count(), "platform": platform.platform(), "quick": args.quick,
        "n_splits": n_splits, "bootstrap": boots, "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "rows_train_file": int((df.source_file == "train.csv").sum()), "rows_test_file": int((df.source_file == "test.csv").sum()),
        "decisions": "reports/decisions.md",
    }

    # ------------------------------------------------------------------ Stage 2 core: repeated splits
    per_split = []          # one dict per (split, model)
    correct = {m: [] for m in MODELS}   # per split correctness arrays (test fold)
    test_idx_all, group_cache = [], []
    importance_rows, lc_rows = [], []
    for s in range(n_splits):
        idx = np.arange(n)
        tr, te = train_test_split(idx, test_size=0.2, stratify=y_all, random_state=s)
        test_idx_all.append(te)
        x_tr, x_te, y_tr, y_te = X_all.iloc[tr], X_all.iloc[te], y_all[tr], y_all[te]
        group_cache.append({g: x_te[g].to_numpy() for g in GROUP_VARS})
        for code in MODELS:
            pred, score, fit_s, model = fit_predict(code, x_tr, y_tr, x_te, s)
            pred_tr = model.predict(x_tr)
            row = {"split": s, "model": code, "fit_seconds": fit_s, "train_accuracy": float(accuracy_score(y_tr, pred_tr)), **metrics(y_te, pred, score)}
            for g in ("Type of Travel", "Class"):
                for lvl in sorted(x_te[g].unique()):
                    mask = (x_te[g] == lvl).to_numpy()
                    row[f"acc[{g}={lvl}]"] = float(accuracy_score(y_te[mask], pred[mask]))
            per_split.append(row)
            correct[code].append((pred == y_te).astype(np.int8))
            if code in ("M2", "M5"):
                # permutation importance on the held-out fold, each original column permuted as a unit
                base = accuracy_score(y_te, pred)
                rng = np.random.default_rng(1000 + s)
                for feat in PREDICTOR_FEATURES:
                    drops = []
                    for r in range(perm_repeats):
                        xp = x_te.copy()
                        xp[feat] = rng.permutation(xp[feat].to_numpy())
                        drops.append(base - accuracy_score(y_te, model.predict(xp)))
                    importance_rows.append({"split": s, "model": code, "feature": feat, "accuracy_drop": float(np.mean(drops))})
        # learning curve (M2, M5): stratified row subsample of the training fold, test fold fixed
        for frac in LC_FRACTIONS:
            if frac < 1.0:
                sub, _ = train_test_split(np.arange(len(tr)), train_size=frac, stratify=y_tr, random_state=s)
            else:
                sub = np.arange(len(tr))
            for code in ("M2", "M5"):
                pred, score, fit_s, _ = fit_predict(code, x_tr.iloc[sub], y_tr[sub], x_te, s)
                lc_rows.append({"split": s, "model": code, "fraction": frac, "train_rows": int(len(sub)), "accuracy": float(accuracy_score(y_te, pred))})
        print(f"split {s} done ({time.perf_counter()-t_start:.0f}s)", flush=True)

    ps = pd.DataFrame(per_split)
    OUT.mkdir(parents=True, exist_ok=True)
    ps.to_csv(OUT / "per_split_metrics.csv", index=False)
    agg = {}
    for code in MODELS:
        d = ps[ps.model == code]
        entry = {"name": NAMES[code]}
        for col in [c for c in ps.columns if c not in ("split", "model")]:
            entry[col] = {"mean": float(d[col].mean()), "std": float(d[col].std(ddof=1)) if len(d) > 1 else 0.0}
        entry["generalisation_gap"] = {"mean": float((d.train_accuracy - d.accuracy).mean()), "std": float((d.train_accuracy - d.accuracy).std(ddof=1))}
        agg[code] = entry
    save("stage2_models.json", {"protocol": "10 stratified 80/20 splits, seeds 0..%d" % (n_splits - 1), "models": agg})

    lc = pd.DataFrame(lc_rows)
    lc_out = {m: [{"fraction": f, "train_rows": int(g.train_rows.mean()), "accuracy_mean": float(g.accuracy.mean()), "accuracy_std": float(g.accuracy.std(ddof=1))}
                  for f, g in lc[lc.model == m].groupby("fraction")] for m in ("M2", "M5")}
    save("stage2_learning_curve.json", lc_out)

    imp = pd.DataFrame(importance_rows)
    imp_out = {}
    for m in ("M2", "M5"):
        g = imp[imp.model == m].groupby("feature").accuracy_drop
        r = pd.DataFrame({"mean": g.mean(), "std": g.std(ddof=1)}).sort_values("mean", ascending=False)
        imp_out[m] = [{"feature": f, "mean": float(v["mean"]), "std": float(v["std"])} for f, v in r.iterrows()]
    save("stage2_importance.json", imp_out)

    # ------------------------------------------------------------------ Stage 3: paired comparison against M3 (D10, D11)
    rng = np.random.default_rng(2026)
    stage3 = {"baseline_model": "M3", "rule": "better only if mean difference > 1 SD of M3 accuracy over splits AND 95% bootstrap interval excludes 0", "comparisons": {}}
    sd_m3 = float(ps[ps.model == "M3"].accuracy.std(ddof=1))
    stage3["baseline_split_sd"] = sd_m3
    pairs = [("M2", "M3"), ("M4", "M3"), ("M5", "M3"), ("M1", "M3"), ("M5", "M2")]
    for a, b in pairs:
        diffs_split = np.array([correct[a][s].mean() - correct[b][s].mean() for s in range(n_splits)])
        boot = np.empty(boots)
        for k in range(boots):
            vals = []
            for s in range(n_splits):
                m_ = len(correct[a][s])
                ii = rng.integers(0, m_, m_)
                vals.append(correct[a][s][ii].mean() - correct[b][s][ii].mean())
            boot[k] = np.mean(vals)
        lo, hi = float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))
        mean_d = float(diffs_split.mean())
        ref_sd = sd_m3 if b == "M3" else float(ps[ps.model == b].accuracy.std(ddof=1))
        if lo > 0 and mean_d > ref_sd:
            verdict = "better"
        elif lo > 0:
            verdict = "not separable (interval above zero but difference within one SD)"
        elif hi < 0:
            verdict = "worse"
        else:
            verdict = "not separable (interval includes zero)"
        stage3["comparisons"][f"{a}_vs_{b}"] = {
            "mean_difference": mean_d, "std_over_splits": float(diffs_split.std(ddof=1)), "ci95": [lo, hi],
            "splits_won": int((diffs_split > 0).sum()), "splits_tied": int((diffs_split == 0).sum()), "n_splits": n_splits,
            "reference_sd": ref_sd, "verdict": verdict, "per_split_difference": [float(v) for v in diffs_split],
        }
    save("stage3_improvement.json", stage3)

    # ------------------------------------------------------------------ Stage 1: reproduction
    stage1 = {"baseline_reported": {"original_variables_accuracy": 0.875, "ten_factor_accuracy": 0.85, "cases": 129880,
                                    "source": "Wang 2023, Tables 13 and 15 (pooled classification tables, no split)"}}
    Xf = X_all.copy()
    Xf["Arrival Delay in Minutes"] = Xf["Arrival Delay in Minutes"].fillna(Xf["Arrival Delay in Minutes"].mean())
    resub = {}
    for code in ("M2", "M3", "M4", "M5"):
        m = make_model(code, 0)
        m.fit(Xf, y_all)
        p = m.predict(Xf)
        resub[code] = {"name": NAMES[code], "accuracy": float(accuracy_score(y_all, p)), **{k: v for k, v in metrics(y_all, p, m.predict_proba(Xf)[:, 1]).items() if k != "accuracy"}}
    stage1["resubstitution_all_129880"] = resub
    stage1["heldout_10_splits"] = {c: {"accuracy": agg[c]["accuracy"], "train_accuracy": agg[c]["train_accuracy"]} for c in ("M2", "M3", "M4", "M5")}
    official = {}
    tr_mask = (df.source_file == "train.csv").to_numpy()
    for code in MODELS:
        pred, score, fit_s, _ = fit_predict(code, X_all[tr_mask], y_all[tr_mask], X_all[~tr_mask], 0)
        official[code] = {"name": NAMES[code], **metrics(y_all[~tr_mask], pred, score)}
    stage1["official_partition_train_file_to_test_file"] = official
    save("stage1_reproduction.json", stage1)

    # ------------------------------------------------------------------ Stage 4: leave-one-group-out
    s4 = {"folds": []}
    rng4 = np.random.default_rng(4040)
    feats_no = lambda g: [f for f in PREDICTOR_FEATURES if f != g]  # noqa: E731
    for g in GROUP_VARS:
        for lvl in sorted(df[g].unique()):
            te_mask = (df[g] == lvl).to_numpy()
            x_tr, x_te, y_tr, y_te = X_all[~te_mask], X_all[te_mask], y_all[~te_mask], y_all[te_mask]
            fold = {"group_variable": g, "held_out_level": lvl, "test_rows": int(te_mask.sum()), "train_rows": int((~te_mask).sum()),
                    "actual_positive_rate": float(y_te.mean()), "train_positive_rate": float(y_tr.mean()), "models": {}}
            for code, feats, tag in (("M0", None, "M0"), ("M1", None, "M1"), ("M2", None, "M2_with_group_feature"), ("M2", feats_no(g), "M2_group_feature_removed"),
                                     ("M5", None, "M5_with_group_feature"), ("M5", feats_no(g), "M5_group_feature_removed")):
                pred, score, _, _ = fit_predict(code, x_tr, y_tr, x_te, 0, feats)
                corr = (pred == y_te).astype(float)
                fold["models"][tag] = {**metrics(y_te, pred, score), "predicted_positive_rate": float(pred.mean()), "accuracy_ci95": boot_ci(corr, rng4, boots)}
            # in-distribution reference: same group's rows inside the Stage 2 splits
            for code in ("M2", "M5"):
                accs = []
                for s in range(n_splits):
                    mask = group_cache[s][g] == lvl
                    accs.append(float(correct[code][s][mask].mean()))
                fold["models"][f"{code}_in_distribution_reference"] = {"accuracy": float(np.mean(accs)), "std_over_splits": float(np.std(accs, ddof=1))}
            s4["folds"].append(fold)
            print("stage4", g, lvl, flush=True)
    save("stage4_generalisation.json", s4)

    env["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    env["total_seconds"] = time.perf_counter() - t_start
    save("environment.json", env)


if __name__ == "__main__":
    main()
