
"""
Velora Configuration

Central configuration settings for the Velora search engine.
"""

import os
from pathlib import Path


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

# Root directory of the Velora project
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Directory for storing application data
DATA_DIR = Path(
    os.getenv("VELORA_DATA_DIR", str(PROJECT_ROOT / "data"))
).expanduser().resolve()

# SQLite database location
DATABASE_PATH = Path(
    os.getenv("VELORA_DATABASE_PATH", str(DATA_DIR / "velora.db"))
).expanduser().resolve()


# --------------------------------------------------
# APPLICATION SETTINGS
# --------------------------------------------------

APP_NAME = "Velora"
APP_VERSION = "0.1.0"
APP_DESCRIPTION = (
    "An intelligent search engine for discovering and exploring information."
)


# --------------------------------------------------
# SERVER SETTINGS
# --------------------------------------------------

HOST = os.getenv("VELORA_HOST", "127.0.0.1")

PORT = int(os.getenv("VELORA_PORT", "8000"))


# --------------------------------------------------
# ENVIRONMENT SETTINGS
# --------------------------------------------------

ENVIRONMENT = os.getenv("VELORA_ENVIRONMENT", "development")


def get_bool(value: str, default: bool = False) -> bool:
    """Convert an environment variable into a Boolean value."""
    if value is None:
        return default

    return value.strip().lower() in {"true", "1", "yes", "on"}


DEBUG = get_bool(os.getenv("VELORA_DEBUG"), default=True)
