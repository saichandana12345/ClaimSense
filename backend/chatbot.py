
import json
import re

from backend.ai_service import ask_ai
from backend.tools import (
    get_claim_details,
    get_policy_details,
    check_missing_documents,
    search_policy_documents_tool,
    update_claim_status_tool,
    create_investigation_note
)

AVAILABLE_TOOLS = {
    "get_claim_details": get_claim_details,
    "get_policy_details": get_policy_details,
    "check_missing_documents": check_missing_documents,
    "search_policy_documents": search_policy_documents_tool,
    "update_claim_status": update_claim_status_tool,
    "create_investigation_note": create_investigation_note
}


def investigator_chat(message, claim_id=None, human_confirmed=False):

    if not isinstance(message, str) or not message.strip():
        return {"status": "error", "message": "Please enter a message."}

    # Use the claim ID mentioned in the question, if provided.
    mentioned_ids = re.findall(r"\bCLM\d+\b", message.upper())

    if len(set(mentioned_ids)) > 1:
        return {
            "status": "error",
            "message": "Please ask about one claim ID at a time."
        }

    target_claim_id = mentioned_ids[0] if mentioned_ids else claim_id

    if target_claim_id:
        claim = get_claim_details(target_claim_id)

        if "error" in claim:
            return {
                "status": "error",
                "message": f"Claim {target_claim_id} not found."
            }

        claim_context = json.dumps(claim, indent=2)
    else:
        claim_context = "No claim selected."

    tool_list = ", ".join(AVAILABLE_TOOLS.keys())

    prompt = f"""
You are ClaimSense Investigator Assistant.

User question:
{message}

Selected claim:
{claim_context}

The claim ID to use is: {target_claim_id}

Available functions:
{tool_list}

Rules:
- Answer using the selected claim and authorised functions.
- Never invent claim or policy details.
- Never generate Python, SQL, or shell commands.
- Never change claim status without human confirmation.
- If a status change is requested without confirmation, explain that approval is required.
- Do not claim a function was executed unless the application executes it.
- When calling claim-related functions, use the claim ID provided above.
- Return JSON only.

JSON format:
{{
  "answer": "Your response to the investigator",
  "tool_name": null,
  "tool_arguments": {{}}
}}

If a function is needed, set tool_name to its exact name and provide its arguments.
Otherwise, set tool_name to null.
"""

    ai_response = ask_ai(prompt)

    if not ai_response:
        return {
            "status": "error",
            "message": "AI service is unavailable."
        }

    try:
        result = json.loads(ai_response)

        if not isinstance(result, dict):
            raise ValueError("AI response must be a JSON object.")

        tool_name = result.get("tool_name")

        if tool_name is None:
            return {
                "status": "success",
                "answer": result.get("answer", "")
            }

        if tool_name not in AVAILABLE_TOOLS:
            return {
                "status": "invalid_tool",
                "message": "The requested function is not authorised."
            }

        arguments = result.get("tool_arguments", {})

        if not isinstance(arguments, dict):
            return {
                "status": "invalid_arguments",
                "message": "Invalid function arguments."
            }

        if tool_name == "update_claim_status":
            arguments["human_confirmed"] = human_confirmed

        if tool_name in [
            "get_claim_details",
            "get_policy_details",
            "check_missing_documents",
            "update_claim_status",
            "create_investigation_note"
        ]:
            if arguments.get("claim_id") != target_claim_id or not target_claim_id:
                return {
                    "status": "invalid_arguments",
                    "message": "The function must use the requested claim ID."
                }

        if tool_name == "search_policy_documents":
            query = arguments.get("query")
            if not isinstance(query, str) or not query.strip():
                return {
                    "status": "invalid_arguments",
                    "message": "A valid policy search query is required."
                }

        allowed_arguments = {
            "get_claim_details": {"claim_id"},
            "get_policy_details": {"claim_id"},
            "check_missing_documents": {"claim_id"},
            "search_policy_documents": {"query"},
            "update_claim_status": {"claim_id", "new_status", "human_confirmed"},
            "create_investigation_note": {"claim_id", "note"}
        }

        if set(arguments) - allowed_arguments[tool_name]:
            return {
                "status": "invalid_arguments",
                "message": "Unexpected function arguments."
            }

        if tool_name == "update_claim_status" and (
            not isinstance(arguments.get("new_status"), str)
        ):
            return {
                "status": "invalid_arguments",
                "message": "A valid new status is required."
            }

        if tool_name == "create_investigation_note" and (
            not isinstance(arguments.get("note"), str)
        ):
            return {
                "status": "invalid_arguments",
                "message": "A valid investigation note is required."
            }

        tool_result = AVAILABLE_TOOLS[tool_name](**arguments)

        return {
            "status": "success",
            "answer": result.get("answer", ""),
            "tool_name": tool_name,
            "tool_result": tool_result
        }

    except (json.JSONDecodeError, ValueError, TypeError) as error:
        return {
            "status": "invalid_response",
            "message": str(error)
        }
