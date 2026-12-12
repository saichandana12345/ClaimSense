
import requests
import os
import time

from dotenv import load_dotenv
from backend.logging_utils import log_ai_usage

load_dotenv()

OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://localhost:11434/api/generate"
)

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")


def ask_ai(prompt):
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0.1,
            "num_predict": 700
        }
    }

    start_time = time.time()

    try:
        response = requests.post(
            OLLAMA_URL,
            json=payload,
            timeout=180
        )

        response.raise_for_status()
        result = response.json()

        duration = time.time() - start_time

        log_ai_usage(
            model=OLLAMA_MODEL,
            status="success",
            prompt_tokens=result.get("prompt_eval_count", 0),
            response_tokens=result.get("eval_count", 0),
            duration_seconds=duration
        )

        return result.get("response", "")

    except (requests.RequestException, ValueError) as error:
        duration = time.time() - start_time

        log_ai_usage(
            model=OLLAMA_MODEL,
            status="error",
            duration_seconds=duration,
            error=type(error).__name__
        )

        print("Ollama API error:", error)
        return None
