
"""
Velora Database Tests

Tests document creation, retrieval, updating,
deletion, pagination and full-text index synchronisation.
"""

import json
import sqlite3
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from backend.database.connection import get_connection
from backend.database.schema import create_schema

from backend.database.operations import (
    calculate_content_hash,
    create_document,
    get_document,
    get_document_by_url,
    update_document,
    delete_document,
    list_documents,
)

from backend.database.search import search_documents


class TestDatabaseOperations(unittest.TestCase):
    """Tests for Velora database operations."""

    def setUp(self):
        """Create an isolated temporary database."""

        self.temp_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_directory.cleanup)

        self.database_path = (
            Path(self.temp_directory.name) / "test_velora.db"
        )

        self.path_patcher = patch(
            "backend.database.connection.DATABASE_PATH",
            self.database_path,
        )

        self.path_patcher.start()
        self.addCleanup(self.path_patcher.stop)

        connection = get_connection()

        try:
            create_schema(connection)
        finally:
            connection.close()

    def test_create_document(self):
        """Test inserting a document."""

        document_id = create_document(
            url="https://example.com/python",
            title="Python Programming",
            content="Python is a programming language.",
        )

        document = get_document(document_id)

        self.assertIsNotNone(document)
        self.assertEqual(document["title"], "Python Programming")
        self.assertEqual(
            document["url"],
            "https://example.com/python"
        )

    def test_document_metadata(self):
        """Test storing and retrieving JSON metadata."""

        metadata = {
            "author": "Velora",
            "category": "Technology",
        }

        document_id = create_document(
            url="https://example.com/technology",
            title="Technology",
            content="Technology information.",
            metadata=metadata,
        )

        document = get_document(document_id)

        self.assertEqual(
            json.loads(document["metadata_json"]),
            metadata,
        )

    def test_get_document_by_url(self):
        """Test retrieving a document using its URL."""

        url = "https://example.com/artificial-intelligence"

        document_id = create_document(
            url=url,
            title="Artificial Intelligence",
            content="AI technology and research.",
        )

        document = get_document_by_url(url)

        self.assertEqual(document["id"], document_id)

    def test_duplicate_url_is_rejected(self):
        """A document URL must be unique."""

        url = "https://example.com/unique"

        create_document(
            url=url,
            title="First Document",
            content="First content.",
        )

        with self.assertRaises(sqlite3.IntegrityError):
            create_document(
                url=url,
                title="Second Document",
                content="Second content.",
            )

    def test_empty_url_is_rejected(self):
        """An empty document URL should raise ValueError."""

        with self.assertRaises(ValueError):
            create_document(
                url="   ",
                title="Test Document",
                content="Test content.",
            )

    def test_empty_title_is_rejected(self):
        """An empty document title should raise ValueError."""

        with self.assertRaises(ValueError):
            create_document(
                url="https://example.com/empty-title",
                title="   ",
                content="Test content.",
            )

    def test_update_document(self):
        """Test updating existing document information."""

        document_id = create_document(
            url="https://example.com/programming",
            title="Programming",
            content="Original content.",
        )

        updated = update_document(
            document_id,
            title="Advanced Programming",
            content="Advanced programming concepts.",
        )

        document = get_document(document_id)

        self.assertTrue(updated)

        self.assertEqual(
            document["title"],
            "Advanced Programming"
        )

        self.assertEqual(
            document["content"],
            "Advanced programming concepts."
        )

    def test_content_hash_changes_after_update(self):
        """Updated content should receive a new hash."""

        document_id = create_document(
            url="https://example.com/hash",
            title="Hash Testing",
            content="Original content.",
        )

        original_document = get_document(document_id)

        update_document(
            document_id,
            content="Completely different content.",
        )

        updated_document = get_document(document_id)

        self.assertNotEqual(
            original_document["content_hash"],
            updated_document["content_hash"],
        )

    def test_content_hash_is_deterministic(self):
        """Identical content should produce identical hashes."""

        first_hash = calculate_content_hash("Velora search")

        second_hash = calculate_content_hash("Velora search")

        self.assertEqual(first_hash, second_hash)

    def test_update_synchronises_search_index(self):
        """Updating content should update the FTS5 index."""

        document_id = create_document(
            url="https://example.com/old-topic",
            title="Old Topic",
            content="This document discusses astronomy.",
        )

        update_document(
            document_id,
            title="Quantum Computing",
            content="This document discusses quantum computing.",
        )

        results = search_documents("quantum", limit=10)

        self.assertTrue(
            any(
                result["id"] == document_id
                for result in results
            )
        )

        old_results = search_documents("astronomy", limit=10)

        self.assertFalse(
            any(
                result["id"] == document_id
                for result in old_results
            )
        )

    def test_delete_document(self):
        """Test deleting a stored document."""

        document_id = create_document(
            url="https://example.com/delete",
            title="Delete Me",
            content="This document will be deleted.",
        )

        deleted = delete_document(document_id)

        self.assertTrue(deleted)
        self.assertIsNone(get_document(document_id))

    def test_delete_synchronises_search_index(self):
        """Deleting a document should remove its search entry."""

        document_id = create_document(
            url="https://example.com/removal",
            title="Removal Testing",
            content="Velora database removal test.",
        )

        delete_document(document_id)

        results = search_documents("removal", limit=10)

        self.assertFalse(
            any(
                result["id"] == document_id
                for result in results
            )
        )

    def test_list_documents(self):
        """Test retrieving multiple documents."""

        for number in range(5):
            create_document(
                url=f"https://example.com/document-{number}",
                title=f"Document {number}",
                content=f"Content for document {number}.",
            )

        documents = list_documents(limit=10)

        self.assertEqual(len(documents), 5)

    def test_document_pagination(self):
        """Test document pagination."""

        for number in range(5):
            create_document(
                url=f"https://example.com/page-{number}",
                title=f"Page {number}",
                content=f"Page content {number}.",
            )

        first_page = list_documents(limit=2, offset=0)

        second_page = list_documents(limit=2, offset=2)

        self.assertEqual(len(first_page), 2)
        self.assertEqual(len(second_page), 2)

        self.assertNotEqual(
            first_page[0]["id"],
            second_page[0]["id"],
        )

    def test_invalid_pagination(self):
        """Invalid pagination values should raise ValueError."""

        with self.assertRaises(ValueError):
            list_documents(limit=0)

        with self.assertRaises(ValueError):
            list_documents(limit=10, offset=-1)

    def test_archived_documents_are_not_searchable(self):
        """Archived documents should not appear in search results."""

        document_id = create_document(
            url="https://example.com/archive",
            title="Archived Document",
            content="This document will be archived.",
        )

        update_document(
            document_id,
            status="archived",
        )

        results = search_documents("archived", limit=10)

        self.assertFalse(
            any(
                result["id"] == document_id
                for result in results
            )
        )


if __name__ == "__main__":
    unittest.main()
