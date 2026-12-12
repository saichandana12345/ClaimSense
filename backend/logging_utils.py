
import json
from datetime import datetime, timezone

from backend.config import LOG_DIR

LOG_FILE = LOG_DIR / "ai_usage.jsonl"


def log_ai_usage(
    model,
    status,
    prompt_tokens=0,
    response_tokens=0,
    duration_seconds=0,
    error=None
):
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model": model,
        "status": status,
        "prompt_tokens": prompt_tokens,
        "response_tokens": response_tokens,
        "duration_seconds": round(duration_seconds, 3),
        "error": error
    }

    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)

        with open(LOG_FILE, "a", encoding="utf-8") as file:
            file.write(json.dumps(entry) + "\n")

    except OSError as logging_error:
        print("Usage logging error:", logging_error)
