
import json

from backend.store import get_all_claims
from backend.ai_service import ask_ai
from prompts.prompt_templates import (
    CLASSIFICATION_PROMPT_V1,
    CLASSIFICATION_PROMPT_V2
)

from backend.config import LOG_DIR


def compare_prompts():

    claims = get_all_claims()

    # Use three representative claims for comparison
    selected_ids = ["CLM1001", "CLM1002", "CLM1006"]

    selected_claims = [
        claim for claim in claims
        if claim.get("claim_id") in selected_ids
    ]

    results = []

    for claim in selected_claims:

        claim_details = json.dumps(claim, indent=2)

        prompts = {
            "version_1": CLASSIFICATION_PROMPT_V1.replace(
                "{claim_details}", claim_details
            ),
            "version_2": CLASSIFICATION_PROMPT_V2.replace(
                "{claim_details}", claim_details
            )
        }

        for version, prompt in prompts.items():

            print(
                f"Comparing {version} for {claim['claim_id']}..."
            )

            response = ask_ai(prompt)

            result = {
                "claim_id": claim["claim_id"],
                "prompt_version": version,
                "response": response
            }

            if response:
                try:
                    result["parsed_response"] = json.loads(response)
                    result["valid_json"] = True
                except json.JSONDecodeError:
                    result["valid_json"] = False
            else:
                result["valid_json"] = False

            results.append(result)

    LOG_DIR.mkdir(parents=True, exist_ok=True)

    output_file = LOG_DIR / "prompt_comparison.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=4, ensure_ascii=False)

    print("Prompt comparison completed.")
    print("Results saved to:", output_file)


if __name__ == "__main__":
    compare_prompts()
