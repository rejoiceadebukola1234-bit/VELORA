

"""
Velora Database Package

Provides a unified interface for database connections,
initialisation, document operations and full-text search.
"""

from pathlib import Path

from backend.config import DATABASE_PATH

from .connection import get_connection
from .schema import create_schema

from .operations import (
    calculate_content_hash,
    create_document,
    get_document,
    get_document_by_url,
    update_document,
    delete_document,
    list_documents,
)

from .search import (
    prepare_search_query,
    search_documents,
    rebuild_search_index,
    optimize_search_index,
)


def initialize_database() -> Path:
    """
    Initialise the Velora database and create its schema.

    Returns the location of the database file.
    """

    connection = get_connection()

    try:
        create_schema(connection)

        return DATABASE_PATH

    finally:
        connection.close()


__all__ = [
    "get_connection",
    "create_schema",
    "initialize_database",
    "calculate_content_hash",
    "create_document",
    "get_document",
    "get_document_by_url",
    "update_document",
    "delete_document",
    "list_documents",
    "prepare_search_query",
    "search_documents",
    "rebuild_search_index",
    "optimize_search_index",
]
