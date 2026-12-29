
"""
Velora Database Connection

Manages SQLite database connections and initialisation.
"""

import sqlite3
from pathlib import Path

from backend.config import DATABASE_PATH


def get_connection() -> sqlite3.Connection:
    """
    Create and return a configured SQLite database connection.
    """

    # Ensure the database directory exists.
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Open the database.
    connection = sqlite3.connect(
        str(DATABASE_PATH),
        timeout=30.0
    )

    try:
        # Return rows as dictionary-like objects.
        connection.row_factory = sqlite3.Row

        # Enable foreign key constraints.
        connection.execute("PRAGMA foreign_keys = ON")

        # Set the database lock timeout to 30 seconds.
        connection.execute("PRAGMA busy_timeout = 30000")

        return connection

    except sqlite3.Error:
        connection.close()
        raise


def initialize_database() -> Path:
    """
    Create the database file if it does not exist
    and verify that a connection can be established.
    """

    connection = get_connection()

    try:
        connection.execute("SELECT 1")

    finally:
        connection.close()

    return DATABASE_PATH
