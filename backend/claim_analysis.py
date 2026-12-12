
from datetime import datetime
import re


def analyse_claim(claim):

    missing_information = []

    # Check required documents
    submitted = set(claim.get("documents_submitted", []))
    required = set(claim.get("required_documents", []))

    missing_documents = sorted(required - submitted)
    missing_information.extend(missing_documents)

    # Check policy validity
    try:
        incident_date = datetime.strptime(
            claim.get("incident_date", ""), "%Y-%m-%d"
        ).date()

        policy_start = datetime.strptime(
            claim.get("policy_valid_from", ""), "%Y-%m-%d"
        ).date()

        policy_end = datetime.strptime(
            claim.get("policy_valid_to", ""), "%Y-%m-%d"
        ).date()

        policy_valid = policy_start <= incident_date <= policy_end

    except (ValueError, TypeError):
        policy_valid = False
        missing_information.append("Valid policy or incident dates")

    # Collect incident information
    description = claim.get("incident_description", "")
    notes = claim.get("additional_notes", "")
    combined_text = description + " " + notes
    lower_text = combined_text.lower()

    # Detect conflicting dates
    date_pattern = (
        r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|"
        r"Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|"
        r"Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|"
        r"Dec(?:ember)?)\s+\d{1,2}(?:,?\s+\d{4})?\b"
    )

    note_dates = re.findall(
        date_pattern, combined_text, re.IGNORECASE
    )

    incident_dates = [claim.get("incident_date", "")]
    incident_dates.extend(note_dates)

    garage_date = claim.get("garage_incident_date")

    if garage_date:
        incident_dates.append(garage_date)

    normalized_dates = set()

    for value in incident_dates:
        try:
            parsed = datetime.strptime(value, "%Y-%m-%d")
        except (ValueError, TypeError):
            parsed = None

        if parsed is None:
            for date_format in ["%B %d, %Y", "%B %d", "%b %d"]:
                try:
                    parsed = datetime.strptime(value, date_format)
                    break
                except (ValueError, TypeError):
                    continue

        if parsed:
            normalized_dates.add(parsed.strftime("%m-%d"))

    date_conflict = len(normalized_dates) > 1

    # Detect conflicting vehicle damage descriptions
    damage_conflict = False

    damage_pairs = [
        ("front bumper", "rear bumper"),
        ("front side", "rear side"),
        ("left side", "right side"),
        ("front door", "rear door"),
        ("left door", "right door")
    ]

    for first, second in damage_pairs:
        if first in lower_text and second in lower_text:
            damage_conflict = True
            break

    # Detect explicit conflict wording
    conflict_keywords = [
        "conflicting date",
        "date conflict",
        "different incident date",
        "inconsistent date",
        "conflicting damage",
        "damage description conflict",
        "inconsistent information",
        "contradictory information"
    ]

    keyword_conflict = any(
        keyword in lower_text for keyword in conflict_keywords
    )

    conflict_detected = (
        date_conflict or damage_conflict or keyword_conflict
    )

    if conflict_detected:
        missing_information.append(
            "Conflicting incident or damage details"
        )

    # Read previous claim count using the dataset field
    previous_claims = claim.get(
        "previous_claim_count",
        claim.get("previous_claims", 0)
    )

    # Calculate risk score
    risk_score = len(missing_documents)

    if previous_claims >= 3:
        risk_score += 2
    elif previous_claims >= 2:
        risk_score += 1

    if not policy_valid:
        risk_score += 2

    if conflict_detected:
        risk_score += 2

    # Determine risk level
    if risk_score >= 5:
        risk_level = "High"
    elif risk_score >= 2:
        risk_level = "Medium"
    else:
        risk_level = "Low"

    # Require manual investigation when needed
    manual_review_required = (
        not policy_valid
        or conflict_detected
        or risk_level == "High"
        or len(missing_documents) > 0
    )

    return {
        "claim_id": claim.get("claim_id"),
        "policy_valid": policy_valid,
        "missing_information": missing_information,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "conflict_detected": conflict_detected,
        "manual_review_required": manual_review_required
    }
