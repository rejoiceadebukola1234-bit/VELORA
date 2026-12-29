
"""
Velora Search Engine Tests

Tests the complete search pipeline, including query
processing, database retrieval, ranking and pagination.
"""

import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from backend.database.connection import get_connection
from backend.database.schema import create_schema
from backend.database.operations import create_document

from backend.engine.search_engine import SearchEngine


class TestSearchEngine(unittest.TestCase):
    """Tests for the complete Velora search engine."""

    def setUp(self):
        """Create an isolated database for each test."""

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

        self.engine = SearchEngine()

    def add_sample_documents(self):
        """Insert documents for search testing."""

        create_document(
            url="https://example.com/python-programming",
            title="Python Programming",
            description="Learn Python programming.",
            content="Python is a powerful programming language.",
        )

        create_document(
            url="https://example.com/python-tutorial",
            title="Programming Tutorial",
            description="Introduction to coding.",
            content="Python tutorials for beginners.",
        )

        create_document(
            url="https://example.com/computer-science",
            title="Computer Science",
            description="Learn about computer systems.",
            content="Computer science explores algorithms and computing.",
        )

    def test_search_returns_matching_documents(self):
        """Search should return documents containing query terms."""

        self.add_sample_documents()

        result = self.engine.search("python")

        self.assertGreater(
            len(result["results"]),
            0,
        )

        self.assertEqual(
            result["query"],
            "python",
        )

    def test_empty_query_returns_no_results(self):
        """An empty query should return an empty result list."""

        result = self.engine.search("   ")

        self.assertEqual(result["results"], [])

        self.assertEqual(result["candidate_count"], 0)

    def test_search_returns_expected_structure(self):
        """Verify the structure of the search response."""

        self.add_sample_documents()

        result = self.engine.search("python")

        self.assertIn("query", result)
        self.assertIn("normalized_query", result)
        self.assertIn("candidate_count", result)
        self.assertIn("results", result)
        self.assertIn("limit", result)
        self.assertIn("offset", result)

        self.assertIn("document", result["results"][0])
        self.assertIn("score", result["results"][0])

    def test_results_are_ranked_by_relevance(self):
        """Better title matches should rank ahead of body matches."""

        self.add_sample_documents()

        result = self.engine.search("python")

        scores = [
            item["score"]
            for item in result["results"]
        ]

        self.assertEqual(
            scores,
            sorted(scores, reverse=True),
        )

        self.assertEqual(
            result["results"][0]["document"]["title"],
            "Python Programming",
        )

    def test_search_limit(self):
        """Search should respect the requested result limit."""

        self.add_sample_documents()

        result = self.engine.search(
            "python",
            limit=1,
        )

        self.assertEqual(
            len(result["results"]),
            1,
        )

        self.assertEqual(result["limit"], 1)

    def test_search_offset(self):
        """Search should support result pagination."""

        self.add_sample_documents()

        first_page = self.engine.search(
            "python",
            limit=1,
            offset=0,
        )

        second_page = self.engine.search(
            "python",
            limit=1,
            offset=1,
        )

        first_id = (
            first_page["results"][0]["document"]["id"]
        )

        second_id = (
            second_page["results"][0]["document"]["id"]
        )

        self.assertNotEqual(first_id, second_id)

    def test_invalid_limit_raises_error(self):
        """Search should reject invalid result limits."""

        with self.assertRaises(ValueError):
            self.engine.search("python", limit=0)

        with self.assertRaises(ValueError):
            self.engine.search("python", limit=101)

    def test_invalid_offset_raises_error(self):
        """Search should reject negative offsets."""

        with self.assertRaises(ValueError):
            self.engine.search("python", offset=-1)

    def test_non_string_query_raises_error(self):
        """Search should reject non-string queries."""

        with self.assertRaises(TypeError):
            self.engine.search(123)

    def test_search_does_not_return_archived_documents(self):
        """Archived documents should be excluded from results."""

        self.add_sample_documents()

        connection = get_connection()

        try:
            connection.execute(
                """
                UPDATE documents
                SET status = 'archived'
                WHERE url = ?
                """,
                ("https://example.com/python-programming",),
            )

            connection.commit()

        finally:
            connection.close()

        result = self.engine.search("python")

        returned_ids = [
            item["document"]["id"]
            for item in result["results"]
        ]        

        self.assertEqual(len(returned_ids), 1)


if __name__ == "__main__":
    unittest.main()
