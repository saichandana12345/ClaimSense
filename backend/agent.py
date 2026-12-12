
from backend.store import get_claim_by_id
from backend.claim_analysis import analyse_claim
from backend.rag import search_policy_documents
from backend.ai_claim_engine import analyse_claim_with_ai
from backend.config import MAX_AGENT_STEPS


def run_investigation_agent(claim_id, max_steps=None):

    if max_steps is None:
        max_steps = MAX_AGENT_STEPS

    if (
        not isinstance(max_steps, int)
        or isinstance(max_steps, bool)
        or max_steps < 1
    ):
        return {
            "status": "error",
            "message": "Maximum steps must be a positive integer."
        }

    max_steps = min(max_steps, 5)
    steps = []

    def add_step(action, status):
        steps.append({
            "step": len(steps) + 1,
            "action": action,
            "status": status
        })

    try:
        # Step 1: Retrieve claim
        claim = get_claim_by_id(claim_id)

        if not claim:
            return {
                "status": "error",
                "message": "Claim not found.",
                "steps": steps
            }

        add_step("Retrieve claim", "completed")

        # Step 2: Check policy validity and missing documents
        if len(steps) >= max_steps:
            return {
                "status": "step_limit_reached",
                "claim_id": claim_id,
                "steps": steps
            }

        basic_analysis = analyse_claim(claim)

        add_step(
            "Check policy validity and missing documents",
            "completed"
        )

        # Step 3: Retrieve relevant policy information
        if len(steps) >= max_steps:
            return {
                "status": "step_limit_reached",
                "claim_id": claim_id,
                "steps": steps,
                "basic_analysis": basic_analysis
            }

        search_query = (
            claim.get("policy_type", "") + " "
            + claim.get("incident_description", "")
        )

        policy_results = search_policy_documents(search_query)

        # Exclude water-damage policies for non-water incidents
        incident = claim.get("incident_description", "").lower()

        is_water_incident = any(
            word in incident
            for word in ["water", "flood", "flooded"]
        )

        if not is_water_incident:
            policy_results = [
                result for result in policy_results
                if "water_damage_policy" not in
                result.get("source", "").lower()
            ]

        add_step(
            "Retrieve policy information",
            "completed" if policy_results else "no_information"
        )

        if not policy_results:
            return {
                "status": "investigation_incomplete",
                "claim_id": claim_id,
                "steps": steps,
                "basic_analysis": basic_analysis,
                "message": (
                    "No relevant policy information found. "
                    "Manual review required."
                ),
                "human_approval_required": True,
                "automatic_decision": False
            }

        # Step 4: Perform AI investigation
        if len(steps) >= max_steps:
            return {
                "status": "step_limit_reached",
                "claim_id": claim_id,
                "steps": steps,
                "basic_analysis": basic_analysis,
                "policy_context": policy_results,
                "human_approval_required": True
            }

        ai_result = analyse_claim_with_ai(claim)

        add_step(
            "Perform AI claim investigation",
            ai_result.get("status", "unknown")
        )

        if ai_result.get("status") != "success":
            return {
                "status": "investigation_incomplete",
                "claim_id": claim_id,
                "steps": steps,
                "basic_analysis": basic_analysis,
                "policy_context": policy_results,
                "ai_result": ai_result,
                "message": "AI investigation failed. Manual review required.",
                "human_approval_required": True,
                "automatic_decision": False
            }

        # Step 5: Prepare recommendation for human approval
        if len(steps) >= max_steps:
            return {
                "status": "step_limit_reached",
                "claim_id": claim_id,
                "steps": steps,
                "basic_analysis": basic_analysis,
                "ai_analysis": ai_result.get("ai_analysis"),
                "policy_context": policy_results,
                "human_approval_required": True
            }

        add_step(
            "Prepare recommendation for human approval",
            "completed"
        )

        return {
            "status": "completed",
            "claim_id": claim_id,
            "steps": steps,
            "basic_analysis": basic_analysis,
            "ai_analysis": ai_result["ai_analysis"],
            "policy_context": policy_results,
            "recommended_action": (
                ai_result["ai_analysis"]["recommended_action"]
            ),
            "human_approval_required": True,
            "automatic_decision": False
        }

    except Exception as error:
        return {
            "status": "error",
            "claim_id": claim_id,
            "message": str(error),
            "steps": steps,
            "human_approval_required": True,
            "automatic_decision": False
        }
