"""
Configuration module for ResumeAI (AI Resume Analyzer).

Loads environment variables from a local `.env` file using python-dotenv
and provides separate configuration classes for development and production.
"""

import os
from dotenv import load_dotenv

# Absolute path to the project root folder (the directory containing config.py)
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Load environment variables from `.env` if the file exists
load_dotenv(os.path.join(BASE_DIR, ".env"))


class BaseConfig:
    """Shared settings inherited by all environments."""

    APP_NAME = "ResumeAI"
    APP_PHASE = "Phase 6 - AI-Powered Resume Analysis"

    # Secret key is always read from the environment (never hardcoded for production)
    SECRET_KEY = os.getenv("SECRET_KEY")

    # Groq API settings (loaded strictly from environment / .env; never expose to frontend)
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    GROQ_MODEL = os.getenv("GROQ_MODEL")
    GROQ_TIMEOUT_SECONDS = float(os.getenv("GROQ_TIMEOUT_SECONDS", "60"))
    GROQ_MAX_RETRIES = min(2, max(0, int(os.getenv("GROQ_MAX_RETRIES", "2"))))

    # Default flags
    DEBUG = False
    TESTING = False

    # Upload directory and size limit (5 MB). Actual PDF handling comes in a later phase.
    _upload_folder = os.getenv("UPLOAD_FOLDER", "uploads")
    UPLOAD_FOLDER = (
        _upload_folder
        if os.path.isabs(_upload_folder)
        else os.path.join(BASE_DIR, _upload_folder)
    )
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB in bytes
    ALLOWED_EXTENSIONS = {"pdf"}

    # Safer cookie defaults
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"


class DevelopmentConfig(BaseConfig):
    """Settings for local development."""

    ENV = "development"
    DEBUG = os.getenv("FLASK_DEBUG", "True").lower() == "true"

    # Convenient fallback ONLY for local development when `.env` is not set yet
    SECRET_KEY = os.getenv("SECRET_KEY") or "dev-only-secret-key-change-in-env"


class ProductionConfig(BaseConfig):
    """Settings for production deployment."""

    ENV = "production"
    DEBUG = False
    SESSION_COOKIE_SECURE = True


# Map environment names (from FLASK_ENV) to their config classes
CONFIG_MAP = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
}

# Keep `Config` as an alias for convenience / backward compatibility
Config = DevelopmentConfig


def get_config(env_name=None):
    """Return the configuration class matching FLASK_ENV (defaults to development)."""
    selected = (env_name or os.getenv("FLASK_ENV", "development")).strip().lower()
    if selected not in CONFIG_MAP:
        valid = ", ".join(CONFIG_MAP.keys())
        raise ValueError(f"Invalid FLASK_ENV '{selected}'. Choose one of: {valid}.")
    return CONFIG_MAP[selected]
