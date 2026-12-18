"""Create the small, deterministic passenger-record catalog used by the PHP API.

Samples 60 rows from dataset/test.csv (fixed seed) so the catalog UI and E2E tests have
real records without shipping the whole dataset inside the PHP image.
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FEATURES = [
    "Gender", "Customer Type", "Type of Travel", "Class", "Age", "Flight Distance",
    "Departure Delay in Minutes", "Arrival Delay in Minutes", "Inflight wifi service",
    "Departure/Arrival time convenient", "Ease of Online booking", "Gate location",
    "Food and drink", "Online boarding", "Seat comfort", "Inflight entertainment",
    "On-board service", "Leg room service", "Baggage handling", "Checkin service",
    "Inflight service", "Cleanliness",
]

frame = pd.read_csv(ROOT / "dataset" / "test.csv")
frame["Arrival Delay in Minutes"] = frame["Arrival Delay in Minutes"].fillna(0)
sample = frame.sample(60, random_state=42).reset_index(drop=True)
rows = []
for index, row in sample.iterrows():
    features = {name: (row[name].item() if hasattr(row[name], "item") else row[name]) for name in FEATURES}
    rows.append({"id": index + 1, "features": features, "satisfaction": row["satisfaction"]})
out = ROOT / "backend-php" / "data" / "catalog_seed.json"
out.write_text(json.dumps(rows, indent=1), encoding="utf-8")
print(f"wrote {len(rows)} records to {out}")
