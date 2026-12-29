
"""
Velora Database Search

Provides full-text searching and search-index
maintenance using SQLite FTS5.
"""

import re
import sqlite3

from backend.database.connection import get_connection


MAX_SEARCH_LIMIT = 100


def prepare_search_query(query: str) -> str:
    """
    Convert ordinary user input into a safe FTS5 query.

    Individual words are quoted and joined with OR,
    allowing results containing any of the search terms.
    """

    if not isinstance(query, str):
        raise TypeError("Search query must be a string.")

    # Extract words and remove punctuation.
    terms = re.findall(r"[^\W_]+", query, flags=re.UNICODE)

    if not terms:
        return ""

    # Quote each term to avoid interpreting user input
    # as FTS5 operators or special query syntax.
    return " OR ".join(f'"{term}"' for term in terms)


def search_documents(
    query: str,
    limit: int = 10,
    offset: int = 0,
) -> list[dict]:
    """
    Search active documents using SQLite FTS5.

    Results are ordered by relevance, with matching
    titles receiving greater importance than content.
    """

    if limit < 1 or limit > MAX_SEARCH_LIMIT:
        raise ValueError(
            f"Limit must be between 1 and {MAX_SEARCH_LIMIT}."
        )

    if offset < 0:
        raise ValueError("Offset cannot be negative.")

    prepared_query = prepare_search_query(query)

    if not prepared_query:
        return []

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT
                documents.id,
                documents.url,
                documents.title,
                documents.description,
                documents.source_type,
                documents.language,
                documents.created_at,
                documents.updated_at,

                snippet(
                    documents_fts,
                    1,
                    '<mark>',
                    '</mark>',
                    ' ... ',
                    24
                ) AS snippet,

                bm25(
                    documents_fts,
                    3.0,
                    1.0
                ) AS relevance

            FROM documents_fts

            INNER JOIN documents
                ON documents.id = documents_fts.rowid

            WHERE documents_fts MATCH ?
              AND documents.status = 'active'

            ORDER BY relevance ASC, documents.updated_at DESC

            LIMIT ? OFFSET ?
            """,
            (
                prepared_query,
                limit,
                offset,
            ),
        )

        return [
            dict(row)
            for row in cursor.fetchall()
        ]

    finally:
        connection.close()


def rebuild_search_index() -> None:
    """
    Rebuild the FTS5 index from the documents table.

    Useful when the search index needs to be
    reconstructed or synchronised.
    """

    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO documents_fts(documents_fts)
            VALUES ('rebuild')
            """
        )

        connection.commit()

    except sqlite3.Error:
        connection.rollback()
        raise

    finally:
        connection.close()


def optimize_search_index() -> None:
    """
    Ask SQLite FTS5 to optimise its search index.
    """

    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO documents_fts(documents_fts)
            VALUES ('optimize')
            """
        )

        connection.commit()

    except sqlite3.Error:
        connection.rollback()
        raise

    finally:
        connection.close()
