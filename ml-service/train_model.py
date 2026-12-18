import json
import sys
from pathlib import Path

import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from airline_satisfaction.analysis import (  # noqa: E402
    PREDICTOR_FEATURES,
    TARGET,
    POSITIVE_LABEL,
    _make_preprocessor,
)
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

DATA = ROOT / "dataset" / "train.csv"
OUTPUT = Path(__file__).resolve().parent

frame = pd.read_csv(DATA)
frame = frame.drop(columns=[column for column in ("Unnamed: 0", "id") if column in frame])
y = (frame[TARGET] == POSITIVE_LABEL).astype(int)
x = frame[PREDICTOR_FEATURES]

pipeline = Pipeline([
    ("preprocessor", _make_preprocessor()),
    ("model", LogisticRegression(max_iter=1000, random_state=42)),
])
pipeline.fit(x, y)

joblib.dump(pipeline, OUTPUT / "model.joblib")
(OUTPUT / "model_metadata.json").write_text(json.dumps({
    "model": "logistic_regression",
    "training_source": "dataset/train.csv",
    "training_rows": int(len(frame)),
    "positive_label": POSITIVE_LABEL,
    "features": PREDICTOR_FEATURES,
    "random_state": 42,
    "note": "Fitted on all supplied training rows for demonstration API use; holdout metrics remain in the research reports.",
}, indent=2) + "\n", encoding="utf-8")
print("Saved ml-service/model.joblib and ml-service/model_metadata.json")
