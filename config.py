"""Application configuration for AI Resume Analyzer and Job Matcher."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    """Default Flask and application configuration."""

    SECRET_KEY = os.environ.get("SECRET_KEY") or os.urandom(24).hex()
    DATABASE_PATH = Path(
        os.environ.get("DATABASE_PATH", str(BASE_DIR / "instance" / "resume_analyzer.db"))
    )
    UPLOAD_FOLDER = Path(
        os.environ.get("UPLOAD_FOLDER", str(BASE_DIR / "uploads"))
    )
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB max upload size
    ALLOWED_EXTENSIONS = {"pdf"}
