
from datetime import date

from backend.store import (
    get_claim_by_id,
    get_all_claims,
    save_claims,
    update_claim_status
)
from backend.rag import search_policy_documents


def get_claim_details(claim_id):
    claim = get_claim_by_id(claim_id)

    if not claim:
        return {"error": "Claim not found."}

    return claim


def get_policy_details(claim_id):
    claim = get_claim_by_id(claim_id)

    if not claim:
        return {"error": "Claim not found."}

    return {
        "claim_id": claim_id,
        "policy_number": claim.get("policy_number"),
        "policy_type": claim.get("policy_type"),
        "valid_from": claim.get("policy_valid_from"),
        "valid_to": claim.get("policy_valid_to"),
        "incident_date": claim.get("incident_date")
    }


def check_missing_documents(claim_id):
    claim = get_claim_by_id(claim_id)

    if not claim:
        return {"error": "Claim not found."}

    submitted = set(claim.get("documents_submitted", []))
    required = set(claim.get("required_documents", []))

    return {
        "claim_id": claim_id,
        "submitted_documents": sorted(submitted),
        "missing_documents": sorted(required - submitted)
    }


def search_policy_documents_tool(query):
    results = search_policy_documents(query, top_k=3)

    return {
        "results": [
            {
                "source": item["source"],
                "content": item["content"]
            }
            for item in results
        ]
    }


def update_claim_status_tool(claim_id, new_status, human_confirmed=False):
    if human_confirmed is not True:
        return {
            "status": "approval_required",
            "message": "Human confirmation is required before changing claim status."
        }

    try:
        claim = update_claim_status(claim_id, new_status)

        if not claim:
            return {"error": "Claim not found."}

        return {
            "status": "success",
            "claim_id": claim_id,
            "new_status": claim["investigation_status"]
        }

    except ValueError as error:
        return {"error": str(error)}


def create_investigation_note(claim_id, note):
    if not isinstance(note, str) or not note.strip():
        return {"error": "Investigation note cannot be empty."}

    claims = get_all_claims()

    for claim in claims:
        if claim.get("claim_id") == claim_id:
            notes = claim.setdefault("investigation_notes", [])

            notes.append({
                "note": note.strip(),
                "created_at": date.today().isoformat()
            })

            save_claims(claims)

            return {
                "status": "success",
                "claim_id": claim_id,
                "message": "Investigation note saved."
            }

    return {"error": "Claim not found."}
