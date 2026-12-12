
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
POLICY_DIR = BASE_DIR / "policy_documents"
VECTOR_STORE_DIR = BASE_DIR / "vector_store"
LOG_DIR = BASE_DIR / "logs"

CLAIMS_FILE = DATA_DIR / "claims.json"

OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://localhost:11434/api/generate"
)

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen2.5:3b"
)

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "nomic-embed-text:latest"
)

MAX_AGENT_STEPS = int(os.getenv("MAX_AGENT_STEPS", "5"))

AI_TIMEOUT = int(os.getenv("AI_TIMEOUT", "180"))

ALLOWED_CLAIM_STATUSES = [
    "Pending",
    "Under Review",
    "Approved",
    "Rejected",
    "More Information Required"
]

for folder in [DATA_DIR, POLICY_DIR, VECTOR_STORE_DIR, LOG_DIR]:
    folder.mkdir(parents=True, exist_ok=True)
