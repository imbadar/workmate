"""All settings are read from backend/.env in one place."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


def _secret(name: str, placeholder: str, min_length: int) -> str:
    value = os.getenv(name, "").strip()
    if value == placeholder or len(value) < min_length:
        raise RuntimeError(f"Set {name} in backend/.env to your own value of at least {min_length} characters.")
    return value


JWT_SECRET = _secret("JWT_SECRET", "replace-with-a-long-random-string", 32)
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "1440"))
REVIEWER_INVITE_CODE = _secret("REVIEWER_INVITE_CODE", "choose-your-own-code", 6)
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")

# Requests allowed per 15 minutes from one IP address
GENERAL_RATE_LIMIT = int(os.getenv("GENERAL_RATE_LIMIT", "100"))
AUTH_RATE_LIMIT = int(os.getenv("AUTH_RATE_LIMIT", "10"))

# Optional AI provider (any OpenAI-compatible chat API). Empty key = built-in fallback planner.
LLM_API_KEY = os.getenv("LLM_API_KEY", "").strip()
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "").strip().rstrip("/")
LLM_MODEL = os.getenv("LLM_MODEL", "").strip()
AI_RATE_LIMIT_PER_HOUR = int(os.getenv("AI_RATE_LIMIT_PER_HOUR", "10"))
