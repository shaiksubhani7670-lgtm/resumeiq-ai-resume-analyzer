"""Application configuration for RESUMEIQ."""

import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Environment-driven Flask and NLP matching configuration."""

    SECRET_KEY = os.environ.get("SECRET_KEY") or os.urandom(32).hex()
    DATABASE_PATH = Path(
        os.environ.get("DATABASE_PATH", str(BASE_DIR / "instance" / "resume_analyzer.db"))
    )
    UPLOAD_FOLDER = Path(
        os.environ.get("UPLOAD_FOLDER", str(BASE_DIR / "instance" / "private_uploads"))
    )
    REPORT_FOLDER = Path(
        os.environ.get("REPORT_FOLDER", str(BASE_DIR / "instance" / "private_reports"))
    )
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH", 5 * 1024 * 1024))
    ALLOWED_EXTENSIONS = {"pdf"}

    # Secure session cookie settings
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=12)

    # Documented matching weights (sum = 1.00)
    MATCH_WEIGHTS = {
        "skill_coverage": 0.45,
        "keyword_coverage": 0.30,
        "text_similarity": 0.25,
    }
