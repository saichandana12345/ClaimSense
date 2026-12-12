
import json
from threading import RLock

from backend.config import CLAIMS_FILE

_store_lock = RLock()

ALLOWED_DOCUMENTS = [
    "Driving License",
    "Vehicle Registration",
    "Policy Copy",
    "Repair Estimate",
    "Accident Photographs"
]


def load_claims():
    with _store_lock:
        try:
            with open(CLAIMS_FILE, "r", encoding="utf-8") as file:
                claims = json.load(file)

            if not isinstance(claims, list):
                raise ValueError("Claims data must be a JSON list.")

            return claims

        except (OSError, json.JSONDecodeError, ValueError) as error:
            raise RuntimeError(f"Unable to load claims: {error}") from error


def save_claims(claims):
    if not isinstance(claims, list):
        raise ValueError("Claims must be provided as a list.")

    with _store_lock:
        temporary_file = CLAIMS_FILE.with_suffix(".tmp")

        try:
            with open(temporary_file, "w", encoding="utf-8") as file:
                json.dump(claims, file, indent=4, ensure_ascii=False)

            temporary_file.replace(CLAIMS_FILE)

        except OSError as error:
            if temporary_file.exists():
                temporary_file.unlink()

            raise RuntimeError(f"Unable to save claims: {error}") from error


def get_all_claims():
    return load_claims()


def get_claim_by_id(claim_id):
    for claim in load_claims():
        if claim.get("claim_id") == claim_id:
            return claim

    return None


def create_claim(claim_data):
    with _store_lock:
        claims = load_claims()

        existing_ids = []

        for claim in claims:
            claim_id = claim.get("claim_id", "")

            if claim_id.startswith("CLM"):
                try:
                    existing_ids.append(int(claim_id[3:]))
                except ValueError:
                    continue

        next_id = max(existing_ids, default=1000) + 1
        new_claim = dict(claim_data)

        new_claim["claim_id"] = f"CLM{next_id}"
        new_claim["previous_claim_count"] = 0
        new_claim["investigation_status"] = "Pending"

        new_claim["required_documents"] = ALLOWED_DOCUMENTS.copy()

        claims.append(new_claim)
        save_claims(claims)

        return new_claim


def update_claim_status(claim_id, new_status):
    allowed_statuses = [
        "Pending",
        "Under Review",
        "Approved",
        "Rejected",
        "More Information Required"
    ]

    if new_status not in allowed_statuses:
        raise ValueError("Invalid investigation status.")

    with _store_lock:
        claims = load_claims()

        for claim in claims:
            if claim.get("claim_id") == claim_id:
                claim["investigation_status"] = new_status
                save_claims(claims)
                return claim

    return None


def add_claim_document(claim_id, document_name):
    if document_name not in ALLOWED_DOCUMENTS:
        raise ValueError("Invalid document name.")

    with _store_lock:
        claims = load_claims()

        for claim in claims:
            if claim.get("claim_id") == claim_id:
                submitted = claim.setdefault("documents_submitted", [])

                if document_name not in submitted:
                    submitted.append(document_name)

                save_claims(claims)
                return claim

    return None
