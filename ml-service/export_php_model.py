"""Export the trained scikit-learn pipeline to JSON so the PHP backend can score it natively.

Usage: python ml-service/export_php_model.py
Writes backend-php/data/model.json and backend-php/tests/fixtures/expected_predictions.json
(reference predictions from scikit-learn used by the PHPUnit parity test).
"""
import json
from pathlib import Path

import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
pipeline = joblib.load(ROOT / "ml-service" / "model.joblib")
meta = json.loads((ROOT / "ml-service" / "model_metadata.json").read_text(encoding="utf-8"))
pre = pipeline.named_steps["preprocessor"]
clf = pipeline.named_steps["model"]

numeric_cols = list(pre.named_transformers_["numeric"].feature_names_in_)
numeric_pipe = pre.named_transformers_["numeric"]
cat_cols = list(pre.named_transformers_["categorical"].feature_names_in_)
onehot = pre.named_transformers_["categorical"].named_steps["onehot"]

model = {
    "model": meta["model"],
    "training_rows": meta["training_rows"],
    "positive_label": meta["positive_label"],
    "numeric_features": numeric_cols,
    "numeric_means": numeric_pipe.named_steps["scaler"].mean_.tolist(),
    "numeric_scales": numeric_pipe.named_steps["scaler"].scale_.tolist(),
    "categorical_features": cat_cols,
    "categories": {c: [str(v) for v in cats] for c, cats in zip(cat_cols, onehot.categories_)},
    "feature_names": [str(n) for n in pre.get_feature_names_out()],
    "coefficients": clf.coef_[0].tolist(),
    "intercept": float(clf.intercept_[0]),
    "features": meta["features"],
}
(ROOT / "backend-php" / "data").mkdir(parents=True, exist_ok=True)
(ROOT / "backend-php" / "data" / "model.json").write_text(json.dumps(model), encoding="utf-8")

# Reference predictions for the parity test (first 25 rows of the sampled test file).
frame = pd.read_csv(ROOT / "dataset" / "test.csv").sample(25, random_state=7)
frame["Arrival Delay in Minutes"] = frame["Arrival Delay in Minutes"].fillna(0)
x = frame[meta["features"]]
proba = pipeline.predict_proba(x)[:, 1]
cases = []
for (_, row), p in zip(x.iterrows(), proba):
    cases.append({"features": {k: (v.item() if hasattr(v, "item") else v) for k, v in row.items()}, "probability_satisfied": float(p)})
fixtures = ROOT / "backend-php" / "tests" / "fixtures"
fixtures.mkdir(parents=True, exist_ok=True)
(fixtures / "expected_predictions.json").write_text(json.dumps(cases, indent=1), encoding="utf-8")
print("exported", len(model["feature_names"]), "features;", len(cases), "reference cases")
