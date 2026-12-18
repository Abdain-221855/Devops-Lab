import json
import os
from pathlib import Path

import joblib
import pandas as pd
from flask import Flask, jsonify, request
from flask_cors import CORS

BASE = Path(__file__).resolve().parent
MODEL = joblib.load(os.environ.get("MODEL_PATH", BASE / "model.joblib"))
METADATA = json.loads(Path(os.environ.get("MODEL_METADATA_PATH", BASE / "model_metadata.json")).read_text(encoding="utf-8"))

CATEGORICALS = {
    "Gender": {"Male", "Female"},
    "Customer Type": {"Loyal Customer", "disloyal Customer"},
    "Type of Travel": {"Personal Travel", "Business travel"},
    "Class": {"Eco", "Eco Plus", "Business"},
}
NUMERIC_BOUNDS = {
    "Age": (7, 85),
    "Flight Distance": (31, 4983),
    "Departure Delay in Minutes": (0, 1592),
    "Arrival Delay in Minutes": (0, 1584),
}
RATINGS = {
    "Inflight wifi service", "Departure/Arrival time convenient", "Ease of Online booking",
    "Gate location", "Food and drink", "Online boarding", "Seat comfort",
    "Inflight entertainment", "On-board service", "Leg room service", "Baggage handling",
    "Checkin service", "Inflight service", "Cleanliness",
}
REQUIRED = list(METADATA["features"])

app = Flask(__name__)
CORS(app, origins=[o.strip() for o in os.environ.get("CORS_ALLOWED_ORIGINS", "http://localhost:4200,http://127.0.0.1:4200").split(",") if o.strip()])

@app.get("/")
def home():
    return jsonify({"message": "Welcome to the Airline Satisfaction Flask API!", "status": "success"})

@app.get("/api/hello")
def hello():
    return jsonify({"message": "Hello from Flask Backend!", "status": "success"})

@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "model_loaded": True, "model": METADATA["model"]})

def validate_payload(payload):
    if not isinstance(payload, dict):
        raise ValueError("JSON body must be an object")
    missing = [name for name in REQUIRED if name not in payload]
    if missing:
        raise ValueError("Missing required fields: " + ", ".join(missing))
    unknown = [name for name in payload if name not in REQUIRED]
    if unknown:
        raise ValueError("Unknown fields: " + ", ".join(unknown))

    cleaned = {}
    for name, allowed in CATEGORICALS.items():
        value = payload[name]
        if value not in allowed:
            raise ValueError(f"Invalid {name}; expected one of: {', '.join(sorted(allowed))}")
        cleaned[name] = value

    for name, (minimum, maximum) in NUMERIC_BOUNDS.items():
        try:
            value = float(payload[name])
        except (TypeError, ValueError):
            raise ValueError(f"{name} must be a number")
        if value != value or value < minimum or value > maximum:
            raise ValueError(f"{name} must be between {minimum} and {maximum}")
        cleaned[name] = value

    for name in RATINGS:
        try:
            value = float(payload[name])
        except (TypeError, ValueError):
            raise ValueError(f"{name} must be a number")
        minimum = 1 if name == "Baggage handling" else 0
        if value < minimum or value > 5 or not value.is_integer():
            raise ValueError(f"{name} must be an integer from {minimum} to 5")
        cleaned[name] = int(value)

    return cleaned

def predict_one(payload):
    cleaned = validate_payload(payload)
    frame = pd.DataFrame([cleaned], columns=REQUIRED)
    probability = float(MODEL.predict_proba(frame)[0, 1])
    predicted_label = "satisfied" if probability >= 0.5 else "neutral or dissatisfied"

    preprocessor = MODEL.named_steps["preprocessor"]
    transformed = preprocessor.transform(frame)
    names = preprocessor.get_feature_names_out()
    coefficients = MODEL.named_steps["model"].coef_[0]
    contributions = transformed.toarray()[0] * coefficients if hasattr(transformed, "toarray") else transformed[0] * coefficients
    ranked = sorted(zip(names, contributions), key=lambda item: abs(item[1]), reverse=True)[:5]

    return {
        "prediction": predicted_label,
        "probability_satisfied": probability,
        "decision_threshold": 0.5,
        "explanation": [{"feature": name, "contribution": float(value)} for name, value in ranked],
        "model": METADATA,
    }

@app.post("/api/predict")
def predict():
    payload = request.get_json(silent=True)
    try:
        return jsonify(predict_one(payload))
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except Exception:
        app.logger.exception("Prediction failed")
        return jsonify({"error": "The model could not process this input"}), 422

@app.post("/api/predict-upload")
def predict_upload():
    if "file" not in request.files:
        return jsonify({"error": "Upload a CSV file in the file field"}), 400
    upload = request.files["file"]
    if not upload.filename.lower().endswith(".csv"):
        return jsonify({"error": "Only CSV files are accepted"}), 400
    try:
        frame = pd.read_csv(upload)
    except Exception:
        return jsonify({"error": "Could not parse the uploaded CSV"}), 400
    if len(frame) == 0:
        return jsonify({"error": "The uploaded CSV has no rows"}), 400
    if len(frame) > 100:
        return jsonify({"error": "A maximum of 100 rows is accepted per upload"}), 400
    missing = [name for name in REQUIRED if name not in frame.columns]
    if missing:
        return jsonify({"error": "Missing required columns: " + ", ".join(missing)}), 400

    predictions = []
    for index, row in frame.loc[:, REQUIRED].iterrows():
        try:
            result = predict_one(row.to_dict())
            predictions.append({"row": int(index) + 1, "prediction": result["prediction"], "probability_satisfied": result["probability_satisfied"]})
        except ValueError as error:
            return jsonify({"error": f"Row {int(index) + 1}: {error}"}), 400
    return jsonify({"count": len(predictions), "predictions": predictions})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=False)
