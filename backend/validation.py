import json

ALLOWED_RISK_LEVELS = ["Low", "Medium", "High"]
ALLOWED_ACTIONS = [
    "Approve for human review",
    "Manual Investigation",
    "Request More Information"
]

REQUIRED_FIELDS = [
    "claim_id",
    "claim_type",
    "missing_information",
    "risk_level",
    "recommended_action",
    "confidence",
    "manual_review_required"
]


def validate_ai_response(response, existing_claim_ids):
    try:
        if isinstance(response, str):
            response = json.loads(response)

        if not isinstance(response, dict):
            raise ValueError("Response must be a JSON object.")

        for field in REQUIRED_FIELDS:
            if field not in response:
                raise ValueError(f"Missing mandatory field: {field}")

        if response["claim_id"] not in existing_claim_ids:
            raise ValueError("Invalid claim ID.")

        if response["risk_level"] not in ALLOWED_RISK_LEVELS:
            raise ValueError("Invalid risk level.")

        if response["recommended_action"] not in ALLOWED_ACTIONS:
            raise ValueError("Invalid recommended action.")

        confidence = response["confidence"]

        if not isinstance(confidence, (int, float)) or isinstance(confidence, bool):
            raise ValueError("Confidence must be a number.")

        if not 0 <= confidence <= 1:
            raise ValueError("Confidence must be between 0 and 1.")

        if not isinstance(response["missing_information"], list):
            raise ValueError("Missing information must be a list.")

        if not isinstance(response["manual_review_required"], bool):
            raise ValueError("Manual review must be true or false.")

        return {
            "valid": True,
            "data": response,
            "error": None
        }

    except (json.JSONDecodeError, ValueError, TypeError) as error:
        return {
            "valid": False,
            "data": None,
            "error": str(error)
        }