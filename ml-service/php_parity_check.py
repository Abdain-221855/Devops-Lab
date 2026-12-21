"""Compare the native PHP scorer with scikit-learn on 2,000 random test records.
Usage: python ml-service/php_parity_check.py   (needs php on the path)"""
import json, subprocess, tempfile
from pathlib import Path
import joblib, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
meta = json.loads((ROOT / "ml-service" / "model_metadata.json").read_text())
model = joblib.load(ROOT / "ml-service" / "model.joblib")
df = pd.read_csv(ROOT / "dataset" / "test.csv").sample(2000, random_state=3)
df["Arrival Delay in Minutes"] = df["Arrival Delay in Minutes"].fillna(0)
x = df[meta["features"]]
rows = [{k: (v.item() if hasattr(v, "item") else v) for k, v in r.items()} for _, r in x.iterrows()]
with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
    json.dump({"rows": rows, "p": model.predict_proba(x)[:, 1].tolist()}, f)
print(subprocess.run(["php", str(ROOT / "backend-php" / "tests" / "parity_bulk.php"), f.name], capture_output=True, text=True).stdout.strip())
