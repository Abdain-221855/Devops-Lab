"""Generate paper/generated.tex (number macros and results tables) from reports/results/*.json and the dataset.
Every figure quoted in prose is a macro defined here, so text and tables cannot disagree.
Run: python paper/make_tables.py"""
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "reports" / "results"
j = lambda n: json.loads((RES / n).read_text())  # noqa: E731
env, s1, s2, s3, s4 = j("environment.json"), j("stage1_reproduction.json"), j("stage2_models.json"), j("stage3_improvement.json"), j("stage4_generalisation.json")
lc, imp = j("stage2_learning_curve.json"), j("stage2_importance.json")
M = s2["models"]
macros: dict[str, str] = {}


def pc(x, d=2): return f"{100 * x:.{d}f}"
def pp(x, d=2):
    if abs(100 * x) < 0.5 * 10 ** (-d):
        return f"{0:.{d}f}"
    return f"{100 * x:.{d}f}".replace("-", "$-$")
def mac(name, value): macros[name] = value


# ---------------------------------------------------------------- dataset facts straight from the CSV files
tr = pd.read_csv(ROOT / "dataset" / "train.csv"); te = pd.read_csv(ROOT / "dataset" / "test.csv")
allx = pd.concat([tr, te], ignore_index=True)
for nm, f in (("Train", tr), ("Test", te), ("All", allx)):
    mac(f"nRows{nm}", f"{len(f):,}".replace(",", "{,}"))
    mac(f"pSat{nm}", pc((f["satisfaction"] == "satisfied").mean()))
    mac(f"nMiss{nm}", f"{int(f['Arrival Delay in Minutes'].isna().sum())}")
mac("pNeutAll", pc((allx["satisfaction"] != "satisfied").mean()))
mac("nTrainRows80", f"{int(0.8 * len(allx)):,}".replace(",", "{,}"))
mac("nTestRows20", f"{len(allx) - int(0.8 * len(allx)):,}".replace(",", "{,}"))
mac("nSplits", str(env["n_splits"])); mac("nBoot", f"{env['bootstrap']:,}".replace(",", "{,}"))
mac("runSeconds", f"{env['total_seconds']:.0f}"); mac("skVersion", env["sklearn"]); mac("pyVersion", env["python"])
mac("pTravelBiz", pc((allx["Type of Travel"] == "Business travel").mean(), 1)); mac("pClassBiz", pc((allx["Class"] == "Business").mean(), 1))
for lvl, key in (("Business travel", "TravelBiz"), ("Personal Travel", "TravelPers")):
    mac(f"pSat{key}", pc((allx[allx["Type of Travel"] == lvl]["satisfaction"] == "satisfied").mean(), 1))
for lvl, key in (("Business", "ClsBiz"), ("Eco", "ClsEco"), ("Eco Plus", "ClsEcoPlus")):
    mac(f"pSat{key}", pc((allx[allx["Class"] == lvl]["satisfaction"] == "satisfied").mean(), 1))
for lvl, key in (("Loyal Customer", "Loyal"), ("disloyal Customer", "Disloyal")):
    mac(f"pSat{key}", pc((allx[allx["Customer Type"] == lvl]["satisfaction"] == "satisfied").mean(), 1))

# ---------------------------------------------------------------- model numbers
for c, v in M.items():
    mac(f"acc{c}", pc(v["accuracy"]["mean"])); mac(f"sd{c}", pc(v["accuracy"]["std"]))
    mac(f"f1{c}", pc(v["macro_f1"]["mean"])); mac(f"auc{c}", f"{v['roc_auc']['mean']:.4f}"); mac(f"aucsd{c}", f"{v['roc_auc']['std']:.4f}")
    mac(f"train{c}", pc(v["train_accuracy"]["mean"])); mac(f"fit{c}", f"{v['fit_seconds']['mean']:.2f}")
    mac(f"gap{c}", pc(v["generalisation_gap"]["mean"]))
    for g, tag in (("Type of Travel=Business travel", "TB"), ("Type of Travel=Personal Travel", "TP"), ("Class=Business", "CB"), ("Class=Eco", "CE"), ("Class=Eco Plus", "CP")):
        mac(f"acc{c}{tag}", pc(v[f"acc[{g}]"]["mean"], 1))
rs, off = s1["resubstitution_all_129880"], s1["official_partition_train_file_to_test_file"]
for c in ("M2", "M3", "M4", "M5"): mac(f"resub{c}", pc(rs[c]["accuracy"]))
for c in M: mac(f"off{c}", pc(off[c]["accuracy"])); mac(f"offAuc{c}", f"{off[c]['roc_auc']:.4f}")
mac("baseOrig", "87.5"); mac("baseFac", "85.0")
cmp_ = s3["comparisons"]
for k, v in cmp_.items():
    dd = 3 if k == "M2_vs_M3" else 2
    mac(f"ad{k.replace('_vs_', 'v')}", f"{abs(100 * v['mean_difference']):.{dd}f}"); mac(f"d{k.replace('_vs_', 'v')}", pp(v["mean_difference"], dd)); mac(f"lo{k.replace('_vs_', 'v')}", pp(v["ci95"][0], dd)); mac(f"hi{k.replace('_vs_', 'v')}", pp(v["ci95"][1], dd))
    mac(f"lost{k.replace('_vs_', 'v')}", str(v["n_splits"] - v["splits_won"] - v["splits_tied"]))
    mac(f"won{k.replace('_vs_', 'v')}", str(v["splits_won"])); mac(f"tie{k.replace('_vs_', 'v')}", str(v["splits_tied"]))
mac("sdBase", pc(s3["baseline_split_sd"]))
for m_ in ("M2", "M5"):
    for r in lc[m_]:
        mac(f"lc{m_}{int(round(100 * r['fraction']))}", pc(r["accuracy_mean"])); mac(f"lcrows{int(round(100 * r['fraction']))}", f"{r['train_rows']:,}".replace(",", "{,}"))
folds = {(f["group_variable"], f["held_out_level"]): f for f in s4["folds"]}
def fa(g, lvl, tag): return pc(folds[(g, lvl)]["models"][tag]["accuracy"], 1)
for (g, lvl), key in {("Type of Travel", "Business travel"): "TB", ("Type of Travel", "Personal Travel"): "TP", ("Class", "Business"): "CB", ("Class", "Eco"): "CE",
                      ("Class", "Eco Plus"): "CP", ("Customer Type", "Loyal Customer"): "CL", ("Customer Type", "disloyal Customer"): "CD", ("Gender", "Female"): "GF", ("Gender", "Male"): "GM"}.items():
    f = folds[(g, lvl)]["models"]
    mac(f"g2{key}", fa(g, lvl, "M2_with_group_feature")); mac(f"g2r{key}", fa(g, lvl, "M2_group_feature_removed")); mac(f"g5{key}", fa(g, lvl, "M5_with_group_feature"))
    mac(f"g0{key}", fa(g, lvl, "M0")); mac(f"gin2{key}", fa(g, lvl, "M2_in_distribution_reference")); mac(f"gin5{key}", fa(g, lvl, "M5_in_distribution_reference"))
    mac(f"gpp{key}", pc(f["M2_with_group_feature"]["predicted_positive_rate"], 1)); mac(f"gact{key}", pc(folds[(g, lvl)]["actual_positive_rate"], 1))
    mac(f"grows{key}", f"{folds[(g, lvl)]['test_rows']:,}".replace(",", "{,}"))
mac("binomSE", f"{100 * (M['M2']['accuracy']['mean'] * (1 - M['M2']['accuracy']['mean']) / len(te) ) ** 0.5:.2f}")
for (g, lvl), key in {("Type of Travel", "Business travel"): "TB", ("Type of Travel", "Personal Travel"): "TP", ("Class", "Business"): "CB", ("Class", "Eco"): "CE", ("Class", "Eco Plus"): "CP", ("Customer Type", "Loyal Customer"): "CL", ("Customer Type", "disloyal Customer"): "CD", ("Gender", "Female"): "GF", ("Gender", "Male"): "GM"}.items():
    mac(f"gtrain{key}", pc(folds[(g, lvl)]["train_positive_rate"], 1))
mac("gmean2", pc(sum(f["models"]["M2_with_group_feature"]["accuracy"] for f in s4["folds"]) / 9, 1))
mac("gmean5", pc(sum(f["models"]["M5_with_group_feature"]["accuracy"] for f in s4["folds"]) / 9, 1))
mac("gmean0", pc(sum(f["models"]["M0"]["accuracy"] for f in s4["folds"]) / 9, 1))
mac("gmeanin2", pc(sum(f["models"]["M2_in_distribution_reference"]["accuracy"] for f in s4["folds"]) / 9, 1))
tr5 = [folds[k]["models"]["M5_with_group_feature"]["accuracy"] - folds[k]["models"]["M2_with_group_feature"]["accuracy"] for k in folds]
mac("g5minus2wins", str(sum(1 for d in tr5 if d > 0)))
imp2, imp5 = imp["M2"], {r["feature"]: r for r in imp["M5"]}
for i, r in enumerate(imp2[:10]):
    mac(f"impName{chr(65 + i)}", r["feature"]); mac(f"impMean{chr(65 + i)}", pc(r["mean"])); mac(f"impSd{chr(65 + i)}", pc(r["std"]))
mac("impTopSum", pc(sum(r["mean"] for r in imp2[:3])))
mac("impfiveWifi", pc(imp5["Inflight wifi service"]["mean"]))
mac("dOrigResub", f"{abs(87.5 - 100 * rs['M3']['accuracy']):.2f}"); mac("dFacResub", f"{abs(85.0 - 100 * rs['M4']['accuracy']):.2f}")
mac("maxRemoveDiff", f"{100 * max(abs(f['models']['M2_with_group_feature']['accuracy'] - f['models']['M2_group_feature_removed']['accuracy']) for f in s4['folds']):.1f}")
mac("ratioBoost", f"{cmp_['M5_vs_M3']['mean_difference'] / s3['baseline_split_sd']:.0f}")
for c in M: mac(f"gapabs{c}", f"{abs(100 * M[c]['generalisation_gap']['mean']):.2f}")
worst = [("Type of Travel", "Business travel"), ("Type of Travel", "Personal Travel"), ("Class", "Business"), ("Customer Type", "Loyal Customer"), ("Customer Type", "disloyal Customer")]
l2 = [100 * (folds[k]["models"]["M2_in_distribution_reference"]["accuracy"] - folds[k]["models"]["M2_with_group_feature"]["accuracy"]) for k in worst]
l5 = [100 * (folds[k]["models"]["M5_in_distribution_reference"]["accuracy"] - folds[k]["models"]["M5_with_group_feature"]["accuracy"]) for k in worst]
mac("lossMtwoLo", f"{min(l2):.0f}"); mac("lossMtwoHi", f"{max(l2):.0f}"); mac("lossMfiveLo", f"{min(l5):.0f}"); mac("lossMfiveHi", f"{max(l5):.0f}")
mac("fitMax", f"{pd.read_csv(RES / 'per_split_metrics.csv').fit_seconds.max():.2f}")
mac("imp5Top", imp["M5"][0]["feature"]); mac("imp5TopV", pc(imp["M5"][0]["mean"]))

# ---------------------------------------------------------------- tables
NAME = {"M0": "M0 Majority class", "M1": "M1 Travel-type rule", "M2": "M2 Logistic regression", "M3": "M3 Logistic regression + TOTAL", "M4": "M4 PCA(10) + logistic regression", "M5": "M5 Gradient boosting"}
T = []

T.append(r"""\begin{table}[!t]
\caption{Dataset summary. Counts and shares are computed from the two source files.}
\label{tab:dataset}
\centering\small
\begin{tabular}{@{}lrrr@{}}
\toprule
 & Train file & Test file & Pooled \\
\midrule
Records & \nRowsTrain & \nRowsTest & \nRowsAll \\
Satisfied (\%) & \pSatTrain & \pSatTest & \pSatAll \\
Missing arrival delay & \nMissTrain & \nMissTest & \nMissAll \\
\midrule
Predictors & \multicolumn{3}{c}{22: 4 categorical, 4 numeric, 14 ratings} \\
Target & \multicolumn{3}{c}{satisfied $=1$, otherwise $0$} \\
\bottomrule
\end{tabular}
\end{table}""")

rowsIII = []
for c, bl in (("M3", r"\baseOrig"), ("M4", r"\baseFac")):
    nm = "M3 Logistic regression + TOTAL (baseline: original variables)" if c == "M3" else "M4 PCA(10) + logistic regression (baseline: ten factors)"
    rowsIII.append(f"{nm} & {bl} & \\resub{c} & \\acc{c} $\\pm$ \\sd{c} & \\off{c} \\\\")
T.append(r"""\begin{table*}[!t]
\caption{Stage 1: reproduction of the baseline study. Accuracy (\%). The baseline values come from the pooled classification tables of the baseline study (Tables 13 and 15 there), which sum to all 129,880 cases and are consistent with in-sample evaluation; the reproduced values use the same pooled 129,880 rows (in-sample), ten held-out splits (mean $\pm$ SD), and the official train-to-test partition.}
\label{tab:repro}
\centering\scriptsize\setlength{\tabcolsep}{4pt}
\begin{tabular}{@{}lcccc@{}}
\toprule
Model & Baseline reported & Reproduced, in-sample & Held-out, 10 splits & Official partition \\
\midrule
""" + "\n".join(rowsIII) + r"""
\bottomrule
\end{tabular}
\end{table*}""")

rowsIV = []
for c in ("M0", "M1", "M2", "M3", "M4", "M5"):
    rowsIV.append(f"{NAME[c]} & \\acc{c} $\\pm$ \\sd{c} & \\f1{c} & \\auc{c} & \\train{c} & \\acc{c}TB / \\acc{c}TP & \\fit{c} \\\\")
T.append(r"""\begin{table*}[!t]
\caption{Stage 2: models and reference rules on ten identical stratified 80/20 splits (mean $\pm$ SD of accuracy; other columns are means). Subgroup accuracy is for business and personal travel passengers.}
\label{tab:models}
\centering\scriptsize\setlength{\tabcolsep}{4pt}
\begin{tabular}{@{}lcccccc@{}}
\toprule
Model & Accuracy (\%) & Macro-F1 (\%) & ROC-AUC & Train accuracy (\%) & Business / personal travel (\%) & Fit time (s) \\
\midrule
""" + "\n".join(rowsIV) + r"""
\bottomrule
\end{tabular}
\end{table*}""")

def verdict_short(v):
    return {"better": "better", "worse": "worse"}.get(v, "n.s.")
rowsV = []
for k, label in (("M2_vs_M3", "M2 vs.\\ M3"), ("M4_vs_M3", "M4 vs.\\ M3"), ("M5_vs_M3", "M5 vs.\\ M3"),
                 ("M1_vs_M3", "M1 vs.\\ M3"), ("M5_vs_M2", "M5 vs.\\ M2")):
    v = cmp_[k]; kk = k.replace("_vs_", "v")
    rowsV.append(f"{label} & \\d{kk} & [\\lo{kk}, \\hi{kk}] & {v['splits_won']}/{v['n_splits']} & {verdict_short(v['verdict'])} \\\\")
T.append(r"""\begin{table}[!t]
\caption{Stage 3: paired differences in accuracy (percentage points, first model minus second) over ten identical splits, with 95\% bootstrap intervals and the number of splits won by the first model. Verdicts follow the decision rule of Section~IV-F (n.s.: not separable).}
\label{tab:improve}
\centering\scriptsize
\begin{tabular}{@{}lrcrl@{}}
\toprule
Comparison & Mean & 95\% interval & Won & Verdict \\
\midrule
""" + "\n".join(rowsV) + r"""
\bottomrule
\end{tabular}
\end{table}""")

rowsVI = []
for i in range(10):
    L = chr(65 + i)
    name = imp2[i]["feature"]
    g = imp5.get(name)
    rowsVI.append(f"{i + 1} & \\impName{L} & \\impMean{L} $\\pm$ \\impSd{L} & " + (f"{pc(g['mean'])}" if g else "--") + r" \\")
T.append(r"""\begin{table}[!t]
\caption{Top ten inputs of the deployed logistic regression (M2) by permutation importance: mean drop in held-out accuracy (percentage points, $\pm$ SD over ten splits) when the column is shuffled. The last column gives the same measure for gradient boosting (M5).}
\label{tab:features}
\centering\small
\begin{tabular}{@{}r>{\raggedright\arraybackslash}p{2.55cm}cc@{}}
\toprule
Rank & Input & Logistic & Boosting \\
\midrule
""" + "\n".join(rowsVI) + r"""
\bottomrule
\end{tabular}
\end{table}""")

order = [("Type of Travel", "Business travel", "TB", "Travel: business"), ("Type of Travel", "Personal Travel", "TP", "Travel: personal"), ("Class", "Business", "CB", "Class: business"),
         ("Class", "Eco", "CE", "Class: eco"), ("Class", "Eco Plus", "CP", "Class: eco plus"), ("Customer Type", "Loyal Customer", "CL", "Customer: loyal"),
         ("Customer Type", "disloyal Customer", "CD", "Customer: disloyal"), ("Gender", "Female", "GF", "Gender: female"), ("Gender", "Male", "GM", "Gender: male")]
rowsVII = []
for g, lvl, k, lab in order:
    ci = folds[(g, lvl)]["models"]["M2_with_group_feature"]["accuracy_ci95"]
    rowsVII.append(f"{lab} & \\grows{k} & \\gact{k} & \\gtrain{k} & \\gpp{k} & \\g0{k} & \\g2{k} [{pc(ci[0], 1)}, {pc(ci[1], 1)}] & \\g2r{k} & \\g5{k} & \\gin2{k} & \\gin5{k} \\\\")
T.append(r"""\begin{table*}[!t]
\caption{Stage 4: leave-one-group-out generalisation. Accuracy (\%) of models trained on all passengers outside the held-out group. ``Actual'' is the share satisfied in the held-out group, ``Training'' the share among the remaining (training) passengers, and ``Predicted'' the share the logistic model (M2) labelled satisfied; ``M2 no variable'' removes the grouping variable from the inputs. The interval is a 95\% bootstrap interval over held-out passengers. The last two columns repeat M2 and M5 on the same group when it was seen in training (ten-split mean).}
\label{tab:generalisation}
\centering\scriptsize\setlength{\tabcolsep}{3pt}
\begin{tabular}{@{}lrccccccccc@{}}
\toprule
Held-out group & Held-out rows & Actual (\%) & Training (\%) & Predicted (\%) & M0 & M2 [95\% interval] & M2 no variable & M5 & M2 seen & M5 seen \\
\midrule
""" + "\n".join(rowsVII) + r"""
\bottomrule
\end{tabular}
\end{table*}""")

WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
def fixnames(text: str) -> str:
    """LaTeX control sequences cannot contain digits: spell them out (accM2 -> accMtwo). A generated macro followed by a space gets {}
    so that the space is not swallowed by TeX."""
    text = re.sub(r"\\(\w+)(?=\s)", lambda m: m.group(0) + "{}" if m.group(1) in macros else m.group(0), text)
    return re.sub(r"\\[A-Za-z][A-Za-z0-9]*", lambda m: re.sub(r"\d", lambda d: WORDS[int(d.group())], m.group()), text)


out = "% generated by paper/make_tables.py from reports/results/*.json: do not edit\n"
out += "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in macros.items())
# tables are emitted as \newcommand-free environments in a separate file so they can be \input at the right place
(Path(__file__).parent / "generated.tex").write_text(fixnames(out), encoding="utf-8")
for i, name in enumerate(("table_dataset", "table_repro", "table_models", "table_improve", "table_features", "table_generalisation")):
    (Path(__file__).parent / f"{name}.tex").write_text(fixnames(T[i]) + "\n", encoding="utf-8")

# ---------------------------------------------------------------- appendix tables
rowsA = []
i5 = {r["feature"]: r for r in imp["M5"]}
for i, r in enumerate(imp2):
    g = i5[r["feature"]]
    rowsA.append(f"{i + 1} & {r['feature']} & {pc(r['mean'])} $\\pm$ {pc(r['std'])} & {pc(g['mean'])} $\\pm$ {pc(g['std'])} \\\\")
TA = [r"""\begin{table}[!t]
\caption{Full permutation-importance ranking (mean accuracy drop in percentage points $\pm$ SD over ten splits) for the selected logistic model and for gradient boosting.}
\label{tab:impfull}
\centering\scriptsize
\begin{tabular}{@{}rp{3.0cm}cc@{}}
\toprule
Rank & Input & Logistic & Boosting \\
\midrule
""" + "\n".join(rowsA) + r"""
\bottomrule
\end{tabular}
\end{table}"""]
psd = pd.read_csv(RES / "per_split_metrics.csv")
rowsB = []
for sp in sorted(psd.split.unique()):
    d = psd[psd.split == sp].set_index("model").accuracy
    rowsB.append(f"{int(sp)} & " + " & ".join(f"{100 * d[c]:.2f}" for c in ("M0", "M1", "M2", "M3", "M4", "M5")) + r" \\")
TA.append(r"""\begin{table}[!t]
\caption{Held-out accuracy (\%) of every model on each of the ten splits (seed in the first column).}
\label{tab:persplit}
\centering\scriptsize\setlength{\tabcolsep}{3pt}
\begin{tabular}{@{}rcccccc@{}}
\toprule
Seed & M0 & M1 & M2 & M3 & M4 & M5 \\
\midrule
""" + "\n".join(rowsB) + r"""
\bottomrule
\end{tabular}
\end{table}""")
for name, tab in zip(("table_impfull", "table_persplit"), TA):
    (Path(__file__).parent / f"{name}.tex").write_text(fixnames(tab) + "\n", encoding="utf-8")

print(len(macros), "macros;", len(T) + len(TA), "tables")
