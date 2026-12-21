"""Draw every chart of the manuscript from reports/results/*.json at final printed size (IEEEtran: column 3.5 in, page 7.16 in).
Run: python paper/make_figures.py"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "reports" / "results"
OUT = Path(__file__).resolve().parent / "figures"
OUT.mkdir(exist_ok=True)
COL, PAGE = 3.5, 7.16
plt.rcParams.update({"font.family": "serif", "font.serif": ["STIXGeneral"], "mathtext.fontset": "stix", "font.size": 7.5,
                     "axes.labelsize": 7.5, "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7, "axes.linewidth": 0.6,
                     "pdf.fonttype": 42, "axes.spines.top": False, "axes.spines.right": False})
C = {"M0": "#9a9a9a", "M1": "#c9a227", "M2": "#1f4e79", "M3": "#4f81bd", "M4": "#6aa84f", "M5": "#b5442f"}
LAB = {"M0": "M0\nMajority", "M1": "M1\nTravel rule", "M2": "M2\nLogistic", "M3": "M3\n+ TOTAL", "M4": "M4\nPCA(10)", "M5": "M5\nBoosting"}
j = lambda n: json.loads((RES / n).read_text())  # noqa: E731

# Fig: learning curve ---------------------------------------------------------------------------------------------
lc = j("stage2_learning_curve.json")
fig, ax = plt.subplots(figsize=(COL, 2.3))
for m, name in (("M2", "M2 logistic regression"), ("M5", "M5 gradient boosting")):
    x = np.array([r["train_rows"] for r in lc[m]]); y = 100 * np.array([r["accuracy_mean"] for r in lc[m]]); s = 100 * np.array([r["accuracy_std"] for r in lc[m]])
    ax.errorbar(x, y, yerr=s, color=C[m], marker="o", ms=3, lw=1, capsize=2, label=name)
ax.set_xscale("log"); ax.set_xlabel("Training rows (log scale)"); ax.set_ylabel("Held-out accuracy (%)")
ax.set_xticks([10390, 25976, 51952, 103904]); ax.set_xticklabels(["10,390\n(10%)", "25,976\n(25%)", "51,952\n(50%)", "103,904\n(100%)"])
ax.minorticks_off(); ax.legend(frameon=False, loc="center right"); ax.grid(axis="y", lw=0.3)
fig.tight_layout(pad=0.4); fig.savefig(OUT / "fig_learning_curve.pdf"); plt.close(fig)

# Fig: model comparison over splits -------------------------------------------------------------------------------
ps = pd.read_csv(RES / "per_split_metrics.csv")
fig, ax = plt.subplots(figsize=(COL, 2.5))
codes = ["M0", "M1", "M2", "M3", "M4", "M5"]
for i, m in enumerate(codes):
    d = 100 * ps[ps.model == m].accuracy.to_numpy()
    ax.scatter(np.full(len(d), i) + np.linspace(-0.15, 0.15, len(d)), d, s=6, color=C[m], zorder=3)
    ax.hlines(d.mean(), i - 0.28, i + 0.28, color="black", lw=1, zorder=4)
ax.set_xticks(range(len(codes))); ax.set_xticklabels([LAB[m] for m in codes], fontsize=6.3)
ax.set_ylabel("Held-out accuracy (%)"); ax.grid(axis="y", lw=0.3); ax.set_ylim(54, 100)
fig.tight_layout(pad=0.4); fig.savefig(OUT / "fig_model_comparison.pdf"); plt.close(fig)

# Fig: permutation importance (selected model) --------------------------------------------------------------------
imp = j("stage2_importance.json")["M2"][:10][::-1]
fig, ax = plt.subplots(figsize=(COL, 2.5))
ax.barh([r["feature"] for r in imp], [100 * r["mean"] for r in imp], xerr=[100 * r["std"] for r in imp], color=C["M2"], capsize=1.5, error_kw={"lw": 0.6})
ax.set_xlabel("Accuracy drop when shuffled (points)")
ax.grid(axis="x", lw=0.3)
fig.tight_layout(pad=0.4); fig.savefig(OUT / "fig_importance.pdf"); plt.close(fig)

# Fig: leave-one-group-out ----------------------------------------------------------------------------------------
s4 = j("stage4_generalisation.json")["folds"]
fig, ax = plt.subplots(figsize=(PAGE, 2.6))
w = 0.2; x = np.arange(len(s4))
series = [("M2, group seen in training", [f["models"]["M2_in_distribution_reference"]["accuracy"] for f in s4], "#9db7d5"),
          ("M2, group withheld", [f["models"]["M2_with_group_feature"]["accuracy"] for f in s4], C["M2"]),
          ("M5, group withheld", [f["models"]["M5_with_group_feature"]["accuracy"] for f in s4], C["M5"]),
          ("M0, group withheld", [f["models"]["M0"]["accuracy"] for f in s4], C["M0"])]
for k, (name, vals, col) in enumerate(series):
    ax.bar(x + (k - 1.5) * w, 100 * np.array(vals), w, label=name, color=col)
ax.set_xticks(x); ax.set_xticklabels([f"{ {'Type of Travel': 'Travel', 'Customer Type': 'Customer'}.get(f['group_variable'], f['group_variable'])}:\n{f['held_out_level'].replace(' Customer','').replace(' travel','').replace(' Travel','').lower()}" for f in s4], fontsize=6.3)
ax.set_ylabel("Accuracy (%)"); ax.legend(frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.16)); ax.set_ylim(0, 100); ax.grid(axis="y", lw=0.3)
fig.tight_layout(pad=0.4); fig.savefig(OUT / "fig_generalisation.pdf"); plt.close(fig)

# Fig: predicted vs actual positive rate under group shift --------------------------------------------------------
fig, ax = plt.subplots(figsize=(COL, 2.4))
act = [100 * f["actual_positive_rate"] for f in s4]; pred = [100 * f["models"]["M2_with_group_feature"]["predicted_positive_rate"] for f in s4]
ax.scatter(act, pred, s=14, color=C["M2"], zorder=3)
for f, a, p in zip(s4, act, pred):
    lab = {"Type of Travel": "Travel", "Customer Type": "Customer"}.get(f["group_variable"], f["group_variable"]) + ": " + \
        f["held_out_level"].replace(" Customer", "").replace(" travel", "").replace(" Travel", "").lower()
    OFF = {"Customer: loyal": (-4, -9), "Travel: business": (4, 3), "Class: business": (4, -9), "Travel: personal": (5, -10), "Customer: disloyal": (5, 4),
           "Class: eco": (-4, 4), "Class: eco plus": (5, -8), "Gender: female": (-4, 5), "Gender: male": (5, -7)}
    o = OFF.get(lab, (3, 3))
    ax.annotate(lab, (a, p), textcoords="offset points", xytext=o, fontsize=6, ha="left" if o[0] > 0 else "right")
ax.plot([0, 80], [0, 80], color="gray", lw=0.6, ls="--"); ax.set_xlim(0, 80); ax.set_ylim(0, 80)
ax.set_xlabel("Actual share satisfied in held-out group (%)"); ax.set_ylabel("Share predicted satisfied (%)"); ax.grid(lw=0.3)
fig.tight_layout(pad=0.4); fig.savefig(OUT / "fig_shift_rates.pdf"); plt.close(fig)
print("figures written:", sorted(p.name for p in OUT.glob("fig_*.pdf")))
