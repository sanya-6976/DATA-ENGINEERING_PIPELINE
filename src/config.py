import os
from pathlib import Path

from dotenv import load_dotenv


# -------------------------
# Project configuration
# -------------------------

# Project root directory.
PROJECT_ROOT = Path(__file__).resolve().parent.parent


# -------------------------
# Environment configuration
# -------------------------

# Select the application environment.
# Development is the default environment.
APP_ENV = os.getenv("APP_ENV", "development").strip().lower()

# Allow only supported environments.
SUPPORTED_ENVIRONMENTS = {"development", "production"}

if APP_ENV not in SUPPORTED_ENVIRONMENTS:
    raise ValueError(
        f"Unsupported APP_ENV: {APP_ENV!r}. "
        "Choose 'development' or 'production'."
    )

# Load the selected environment file first.
ENV_FILE = PROJECT_ROOT / f".env.{APP_ENV}"

load_dotenv(ENV_FILE, override=False)

# Use the root .env as a fallback only in development.
# Production must use its own environment configuration.
if APP_ENV == "development":
    load_dotenv(PROJECT_ROOT / ".env", override=False)


# -------------------------
# Configuration helpers
# -------------------------

def read_integer_setting(name, default):
    """Read an environment variable and ensure it is an integer."""

    value = os.getenv(name, str(default))

    try:
        return int(value)
    except ValueError as error:
        raise ValueError(
            f"{name} must be a valid integer. Received: {value!r}"
        ) from error


# -------------------------
# Application settings
# -------------------------

class Settings:
    """Centralized application configuration."""

    PROJECT_ROOT = PROJECT_ROOT

    # -------------------------
    # Environment configuration
    # -------------------------

    APP_ENV = APP_ENV
    ENV_FILE = ENV_FILE

    # -------------------------
    # Database configuration
    # -------------------------

    POSTGRES_HOST = os.getenv("POSTGRES_HOST", "127.0.0.1").strip()
    POSTGRES_PORT = read_integer_setting("POSTGRES_PORT", 5432)

    POSTGRES_DB = os.getenv("POSTGRES_DB")
    POSTGRES_USER = os.getenv("POSTGRES_USER")
    POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD")

    DB_CONNECT_TIMEOUT = read_integer_setting(
        "DB_CONNECT_TIMEOUT", 5
    )

    # -------------------------
    # File path configuration
    # -------------------------

    DATA_DIR = PROJECT_ROOT / "data"

    RAW_DATA_DIR = DATA_DIR / "raw"
    CUSTOMERS_CSV = RAW_DATA_DIR / "customers_test.csv"

    REJECTED_DIR = DATA_DIR / "rejected"

    # -------------------------
    # Logging configuration
    # -------------------------

    LOG_DIR = PROJECT_ROOT / "logs"

    LOG_FILE = LOG_DIR / "etl_pipeline.log"
    JSON_LOG_FILE = LOG_DIR / "etl_pipeline.jsonl"

    # -------------------------
    # Configuration validation
    # -------------------------

    @classmethod
    def validate(cls):
        """Validate configuration values."""

        if cls.APP_ENV not in SUPPORTED_ENVIRONMENTS:
            raise ValueError(
                f"Unsupported APP_ENV: {cls.APP_ENV!r}."
            )

        if not cls.POSTGRES_HOST:
            raise ValueError("POSTGRES_HOST cannot be empty.")

        if not 1 <= cls.POSTGRES_PORT <= 65535:
            raise ValueError(
                "POSTGRES_PORT must be between 1 and 65535."
            )

        if cls.DB_CONNECT_TIMEOUT <= 0:
            raise ValueError(
                "DB_CONNECT_TIMEOUT must be greater than zero."
            )

    @classmethod
    def validate_database_settings(cls):
        """Ensure all required database credentials are available."""

        cls.validate()

        required_settings = {
            "POSTGRES_DB": cls.POSTGRES_DB,
            "POSTGRES_USER": cls.POSTGRES_USER,
            "POSTGRES_PASSWORD": cls.POSTGRES_PASSWORD,
        }

        missing_settings = [
            name
            for name, value in required_settings.items()
            if not value or not value.strip()
        ]

        if missing_settings:
            raise ValueError(
                "Missing required database settings: "
                + ", ".join(missing_settings)
            )

        # Production must never use template placeholder credentials.
        if cls.APP_ENV == "production":
            placeholder_values = {
                "POSTGRES_HOST": "replace_with_production_host",
                "POSTGRES_DB": "replace_with_production_database",
                "POSTGRES_USER": "replace_with_production_user",
                "POSTGRES_PASSWORD": "replace_with_secure_production_password",
            }

            placeholder_settings = [
                name
                for name, placeholder in placeholder_values.items()
                if getattr(cls, name).strip() == placeholder
            ]

            if placeholder_settings:
                raise ValueError(
                    "Production settings contain placeholder values: "
                    + ", ".join(placeholder_settings)
                )


# -------------------------
# Shared settings instance
# -------------------------

settings = Settings()
