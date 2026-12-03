import os
from pathlib import Path

from dotenv import load_dotenv


# Project root directory.
# config.py is inside src/, so its parent directory is the project root.
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load environment variables from the project root.
load_dotenv(PROJECT_ROOT / ".env")


class Settings:
    """Centralized application configuration."""

    # -------------------------
    # Database configuration
    # -------------------------
    PROJECT_ROOT = PROJECT_ROOT

    POSTGRES_HOST = os.getenv("POSTGRES_HOST", "127.0.0.1")
    POSTGRES_PORT = int(os.getenv("POSTGRES_PORT", "5432"))

    POSTGRES_DB = os.getenv("POSTGRES_DB")
    POSTGRES_USER = os.getenv("POSTGRES_USER")
    POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD")

    DB_CONNECT_TIMEOUT = int(
        os.getenv("DB_CONNECT_TIMEOUT", "5")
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


# Shared settings instance.
settings = Settings()