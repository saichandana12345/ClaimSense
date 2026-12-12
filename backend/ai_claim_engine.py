
import re

from backend.ai_service import ask_ai
from backend.claim_analysis import analyse_claim
from backend.rag import search_policy_documents
from backend.validation import validate_ai_response


def format_indian_currency(value):
    try:
        amount = int(float(value))
    except (ValueError, TypeError):
        return "Amount unavailable"

    digits = str(abs(amount))

    if len(digits) > 3:
        last_three = digits[-3:]
        remaining = digits[:-3]
        groups = []

        while remaining:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]

        formatted = ",".join(groups + [last_three])
    else:
        formatted = digits

    if amount < 0:
        formatted = "-" + formatted

    return f"₹{formatted}"


def remove_unverified_amounts(summary):
    pattern = (
        r"(?i)(?:"
        r"₹\s*[\d,]+(?:\.\d+)?"
        r"|(?<![A-Za-z])(?:rs\.?|inr|usd)\s*[\d,]+(?:\.\d+)?"
        r"|\$\s*[\d,]+(?:\.\d+)?"
        r"|[\d,]+(?:\.\d+)?\s*(?:rupees|inr|usd|dollars)\b"
        r")"
    )

    summary = re.sub(pattern, "", str(summary))
    summary = re.sub(r"\s+", " ", summary)
    summary = re.sub(r"\s+([.,;])", r"\1", summary)

    return summary.strip(" ,;.-")


def analyse_claim_with_ai(claim):

    # Step 1: Perform trusted Python analysis
    basic_analysis = analyse_claim(claim)

    description = (
        claim.get("incident_description", "") + " "
        + claim.get("additional_notes", "")
    ).lower()

    policy_type = claim.get("policy_type", "").lower()

    # Step 2: Classify the incident using claim evidence
    if any(word in description for word in [
        "flood", "flooding", "water entered",
        "water damage", "submerged"
    ]):
        expected_claim_type = "Water damage"

    elif policy_type in ["third party", "third-party"] and any(
        word in description for word in [
            "own vehicle", "my vehicle", "insured vehicle",
            "vehicle repair", "own car", "own-vehicle"
        ]
    ):
        expected_claim_type = "Own damage"

    elif "third party" in description or "third-party" in description:
        expected_claim_type = "Third-party damage"

    elif any(word in description for word in [
        "divider", "collision", "collided", "crashed",
        "hit a vehicle", "hit a wall", "accident"
    ]):
        expected_claim_type = "Accidental damage"

    else:
        expected_claim_type = "Unclear/insufficient information"

    if basic_analysis.get("conflict_detected"):
        expected_claim_type = "Unclear/insufficient information"

    # Step 3: Retrieve relevant policy documents
    policy_file_map = {
        "comprehensive": "comprehensive_policy.txt",
        "third party": "third_party_policy.txt",
        "third-party": "third_party_policy.txt",
        "zero depreciation": "depreciation_repair_policy.txt"
    }

    relevant_policy = policy_file_map.get(policy_type)
    water_incident = expected_claim_type == "Water damage"

    search_query = (
        claim.get("policy_type", "") + " "
        + claim.get("incident_description", "")
    )

    policy_results = search_policy_documents(
        search_query,
        top_k=5
    )

    if relevant_policy:
        policy_results = [
            item for item in policy_results
            if item["source"] == relevant_policy
        ]

    if water_incident:
        water_results = search_policy_documents(
            "Flood water damage water entering vehicle engine coverage exclusions",
            top_k=5
        )

        water_results = [
            item for item in water_results
            if item["source"] == "water_damage_policy.txt"
        ]

        existing = {
            (item["source"], item["content"])
            for item in policy_results
        }

        for item in water_results:
            if (item["source"], item["content"]) not in existing:
                policy_results.append(item)

    else:
        policy_results = [
            item for item in policy_results
            if item["source"] != "water_damage_policy.txt"
        ]

    policy_context = "\n\n".join(
        f"Source: {item['source']}\nContent: {item['content']}"
        for item in policy_results
    )

    if not policy_context:
        policy_context = "No relevant policy information was found."

    # Step 4: Prepare the AI prompt
    prompt = f"""
You are ClaimSense, a motor insurance investigation assistant.

Claim ID: {claim['claim_id']}
Policy type: {claim['policy_type']}
Incident: {claim['incident_description']}
Additional notes: {claim.get('additional_notes', '')}

Policy validity confirmed by Python: {basic_analysis['policy_valid']}
Expected claim classification: {expected_claim_type}
Missing information: {basic_analysis['missing_information']}
Risk level calculated by Python: {basic_analysis['risk_level']}
Conflicting details detected: {basic_analysis.get('conflict_detected', False)}

Retrieved policy information:
{policy_context}

Important rules:
- Use the expected claim classification.
- Do not invent facts or policy clauses.
- Rain alone does not mean flood or water damage.
- Use only retrieved policy information for coverage explanations.
- Do not mention another policy type.
- Do not contradict Python policy validity results.
- Mention conflicting details when detected.
- If information is insufficient, recommend manual investigation.
- A high claim amount alone does not mean high risk.
- Do not include claim amounts or currency in the claim summary.
- Never automatically approve or reject a claim.
- Return complete valid JSON only.

Return exactly these fields:
{{
    "claim_id": "{claim['claim_id']}",
    "claim_type": "{expected_claim_type}",
    "missing_information": [],
    "risk_level": "{basic_analysis['risk_level']}",
    "recommended_action": "Manual Investigation",
    "confidence": 0.75,
    "manual_review_required": true,
    "claim_summary": "Factual summary without claim amount.",
    "coverage_explanation": "Explain only retrieved policy information.",
    "policy_references": []
}}
"""

    # Step 5: Call Ollama
    ai_response = ask_ai(prompt)

    if not ai_response:
        return {
            "status": "error",
            "message": "AI service is unavailable.",
            "basic_analysis": basic_analysis,
            "human_approval_required": True
        }

    # Step 6: Validate the AI response
    validation = validate_ai_response(
        ai_response,
        existing_claim_ids=[claim["claim_id"]]
    )

    if not validation["valid"]:
        return {
            "status": "invalid_response",
            "message": validation["error"],
            "basic_analysis": basic_analysis,
            "human_approval_required": True
        }

    ai_analysis = validation["data"]

    # Step 7: Enforce trusted Python results
    ai_analysis["claim_id"] = claim["claim_id"]
    ai_analysis["claim_type"] = expected_claim_type

    ai_analysis["missing_information"] = list(
        basic_analysis["missing_information"]
    )

    ai_analysis["risk_level"] = basic_analysis["risk_level"]

    # Use the original claim record for the verified amount
    verified_amount = format_indian_currency(
        claim.get("claim_amount")
    )

    summary = remove_unverified_amounts(
        ai_analysis.get("claim_summary", "")
    )

    if summary:
        ai_analysis["claim_summary"] = (
            f"{summary} Claim amount: {verified_amount}."
        )
    else:
        ai_analysis["claim_summary"] = (
            f"Claim amount: {verified_amount}."
        )

    ai_analysis["claim_amount"] = claim.get("claim_amount")
    ai_analysis["claim_amount_display"] = verified_amount

    # Step 8: Use verified policy references
    ai_analysis["policy_references"] = list(dict.fromkeys(
        item["source"] for item in policy_results
    ))

    # Step 9: Enforce human review
    manual_review = (
        basic_analysis["manual_review_required"]
        or not policy_results
        or ai_analysis["confidence"] < 0.70
        or ai_analysis["manual_review_required"]
        or expected_claim_type == "Unclear/insufficient information"
    )

    ai_analysis["manual_review_required"] = manual_review

    if not basic_analysis["policy_valid"]:
        ai_analysis["recommended_action"] = "Manual Investigation"

    elif basic_analysis.get("conflict_detected"):
        ai_analysis["recommended_action"] = "Manual Investigation"

    elif basic_analysis["missing_information"]:
        ai_analysis["recommended_action"] = "Request More Information"

    elif manual_review:
        ai_analysis["recommended_action"] = "Manual Investigation"

    else:
        ai_analysis["recommended_action"] = "Approve for human review"

    # Step 10: Return the final result
    return {
        "status": "success",
        "basic_analysis": basic_analysis,
        "ai_analysis": ai_analysis,
        "policy_context": policy_results,
        "human_approval_required": True
    }
