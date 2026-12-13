"""Settings. Values come from the .env file, so secrets stay out of the code."""

import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MAX_EMAIL_LENGTH = 10_000  # Characters. Keeps cost and response time predictable.


def load_settings():
    """Read .env and return the app's settings as a dictionary."""
    load_dotenv(PROJECT_ROOT / ".env")
    return {
        "AI_MODE": os.getenv("AI_MODE", "openai").strip().lower(),
        "OPENAI_API_KEY": os.getenv("OPENAI_API_KEY", "").strip(),
        "OPENAI_MODEL": os.getenv("OPENAI_MODEL", "").strip() or "gpt-6-luna",
        "OPENAI_REASONING_EFFORT": os.getenv("OPENAI_REASONING_EFFORT", "low").strip(),
        "TEAM_NAME": os.getenv("TEAM_NAME", "").strip() or "Creator Partnerships Team",
        "SECRET_KEY": os.getenv("SECRET_KEY", "").strip() or secrets.token_hex(32),
        "DATABASE": str(PROJECT_ROOT / "instance" / "emails.db"),
        "LOG_FILE": str(PROJECT_ROOT / "logs" / "app.log"),
        "EVALUATION_FILE": str(PROJECT_ROOT / "instance" / "evaluation_results.json"),
    }
