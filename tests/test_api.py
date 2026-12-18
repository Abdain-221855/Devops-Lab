import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ml-service"))

from app import app


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()

    def test_health(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["model_loaded"])

    def test_missing_field_is_rejected(self):
        response = self.client.post("/api/predict", json={"Age": 35})
        self.assertEqual(response.status_code, 400)
        self.assertIn("Missing required fields", response.get_json()["error"])

    def test_unknown_field_is_rejected(self):
        payload = self.valid_payload()
        payload["target"] = "satisfied"
        response = self.client.post("/api/predict", json=payload)
        self.assertEqual(response.status_code, 400)

    def test_valid_prediction(self):
        response = self.client.post("/api/predict", json=self.valid_payload())
        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertIn(body["prediction"], {"satisfied", "neutral or dissatisfied"})
        self.assertGreaterEqual(body["probability_satisfied"], 0.0)
        self.assertLessEqual(body["probability_satisfied"], 1.0)

    @staticmethod
    def valid_payload():
        return {
            "Gender": "Female", "Customer Type": "Loyal Customer",
            "Type of Travel": "Business travel", "Class": "Business",
            "Age": 35, "Flight Distance": 1200,
            "Departure Delay in Minutes": 0, "Arrival Delay in Minutes": 0,
            "Inflight wifi service": 4, "Departure/Arrival time convenient": 4,
            "Ease of Online booking": 4, "Gate location": 4, "Food and drink": 4,
            "Online boarding": 4, "Seat comfort": 4, "Inflight entertainment": 4,
            "On-board service": 4, "Leg room service": 4, "Baggage handling": 4,
            "Checkin service": 4, "Inflight service": 4, "Cleanliness": 4,
        }


if __name__ == "__main__":
    unittest.main()
