
"""
Velora Database Operations

Provides functions for creating, retrieving,
updating and deleting stored documents.
"""

import hashlib
import json
import sqlite3

from typing import Any

from backend.database.connection import get_connection


def calculate_content_hash(content: str) -> str:
    """Generate a SHA-256 hash for document content."""

    return hashlib.sha256(
        content.encode("utf-8")
    ).hexdigest()


def create_document(
    url: str,
    title: str,
    content: str,
    description: str = "",
    source_type: str = "web",
    language: str = "unknown",
    metadata: dict[str, Any] | None = None,
) -> int:
    """
    Store a new document in the database.

    Returns the ID of the newly created document.
    """

    if not url.strip():
        raise ValueError("Document URL cannot be empty.")

    if not title.strip():
        raise ValueError("Document title cannot be empty.")

    metadata_json = json.dumps(metadata or {})

    content_hash = calculate_content_hash(content)

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            INSERT INTO documents (
                url,
                title,
                content,
                description,
                source_type,
                language,
                content_hash,
                metadata_json,
                indexed_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """,
            (
                url,
                title,
                content,
                description,
                source_type,
                language,
                content_hash,
                metadata_json,
            ),
        )

        connection.commit()

        return cursor.lastrowid

    finally:
        connection.close()


def get_document(document_id: int) -> dict | None:
    """Retrieve a document using its ID."""

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT *
            FROM documents
            WHERE id = ?
            """,
            (document_id,),
        )

        document = cursor.fetchone()

        return dict(document) if document else None

    finally:
        connection.close()


def get_document_by_url(url: str) -> dict | None:
    """Retrieve a document using its URL."""

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT *
            FROM documents
            WHERE url = ?
            """,
            (url,),
        )

        document = cursor.fetchone()

        return dict(document) if document else None

    finally:
        connection.close()


def update_document(
    document_id: int,
    **updates: Any,
) -> bool:
    """
    Update an existing document.

    Only approved document fields can be updated.
    Returns True when a document is updated.
    """

    allowed_fields = {
        "url",
        "title",
        "content",
        "description",
        "source_type",
        "language",
        "metadata_json",
        "status",
    }

    updates = {
        key: value
        for key, value in updates.items()
        if key in allowed_fields
    }

    if not updates:
        return False

    if "url" in updates and not str(updates["url"]).strip():
        raise ValueError("Document URL cannot be empty.")

    if "title" in updates and not str(updates["title"]).strip():
        raise ValueError("Document title cannot be empty.")

    if "metadata_json" in updates and isinstance(
        updates["metadata_json"], dict
    ):
        updates["metadata_json"] = json.dumps(
            updates["metadata_json"]
        )

    if "content" in updates:
        updates["content_hash"] = calculate_content_hash(
            updates["content"]
        )
        updates["indexed_at"] = "CURRENT_TIMESTAMP"

    fields = ", ".join(
        f"{field} = ?" for field in updates
    )

    values = [
        value
        for field, value in updates.items()
        if field != "indexed_at"
    ]

    if "indexed_at" in updates:
        fields = fields.replace(
            "indexed_at = ?",
            "indexed_at = CURRENT_TIMESTAMP"
        )

    fields += ", updated_at = CURRENT_TIMESTAMP"

    connection = get_connection()

    try:
        cursor = connection.execute(
            f"""
            UPDATE documents
            SET {fields}
            WHERE id = ?
            """,
            (*values, document_id),
        )

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()


def delete_document(document_id: int) -> bool:
    """Delete a document using its ID."""

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            DELETE FROM documents
            WHERE id = ?
            """,
            (document_id,),
        )

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()


def list_documents(
    limit: int = 20,
    offset: int = 0,
) -> list[dict]:
    """Retrieve documents using pagination."""

    if limit < 1 or offset < 0:
        raise ValueError("Invalid pagination values.")

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT *
            FROM documents
            ORDER BY id DESC
            LIMIT ? OFFSET ?
            """,
            (limit, offset),
        )

        return [
            dict(document)
            for document in cursor.fetchall()
        ]

    finally:
        connection.close()
