
import json
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app import app
from backend.validation import validate_ai_response
from backend.agent import run_investigation_agent
from backend import agent


client = TestClient(app)


class TestClaimSense(unittest.TestCase):

    def test_health_endpoint(self):
        response = client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "healthy")

    def test_home_endpoint(self):
        response = client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "running")

    def test_list_claims(self):
        response = client.get("/claims")
        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.json(), list)

    def test_unknown_claim(self):
        response = client.get("/claims/UNKNOWN")
        self.assertEqual(response.status_code, 404)

    def test_chat_empty_message(self):
        response = client.post("/chat", json={"message": ""})
        self.assertEqual(response.status_code, 422)

    def test_status_requires_human_confirmation(self):
        response = client.post(
            "/claims/CLM1001/status",
            json={
                "new_status": "Under Review",
                "human_confirmed": False
            }
        )
        self.assertEqual(response.status_code, 403)

    def test_invalid_status_is_rejected(self):
        response = client.post(
            "/claims/CLM1001/status",
            json={
                "new_status": "Invalid Status",
                "human_confirmed": True
            }
        )
        self.assertEqual(response.status_code, 400)

    def test_agent_rejects_invalid_step_limit(self):
        result = run_investigation_agent("CLM1001", max_steps=0)
        self.assertEqual(result["status"], "error")

    def test_agent_stops_at_one_step(self):
        sample_claim = {"claim_id": "CLM1001"}

        with patch.object(
            agent,
            "get_claim_by_id",
            return_value=sample_claim
        ):
            result = run_investigation_agent(
                "CLM1001",
                max_steps=1
            )

        self.assertEqual(result["status"], "step_limit_reached")
        self.assertEqual(len(result["steps"]), 1)

    def test_invalid_ai_json(self):
        result = validate_ai_response(
            "This is not JSON",
            existing_claim_ids=["CLM1001"]
        )
        self.assertFalse(result["valid"])

    def test_unknown_claim_id_in_ai_response(self):
        ai_data = {
            "claim_id": "UNKNOWN",
            "claim_type": "Accidental damage",
            "missing_information": [],
            "risk_level": "Low",
            "recommended_action": "Manual Investigation",
            "confidence": 0.8,
            "manual_review_required": True
        }

        result = validate_ai_response(
            json.dumps(ai_data),
            existing_claim_ids=["CLM1001"]
        )

        self.assertFalse(result["valid"])

    def test_invalid_risk_level(self):
        ai_data = {
            "claim_id": "CLM1001",
            "claim_type": "Accidental damage",
            "missing_information": [],
            "risk_level": "Extreme",
            "recommended_action": "Manual Investigation",
            "confidence": 0.8,
            "manual_review_required": True
        }

        result = validate_ai_response(
            json.dumps(ai_data),
            existing_claim_ids=["CLM1001"]
        )

        self.assertFalse(result["valid"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
