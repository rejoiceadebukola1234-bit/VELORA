
"""
Velora Query Processor Tests

Tests query normalisation, term extraction,
Unicode handling and input validation.
"""

import unittest

from backend.engine.query_processor import (
    ProcessedQuery,
    QueryProcessor,
    process_query,
)


class TestQueryProcessor(unittest.TestCase):
    """Tests for the Velora query processor."""

    def setUp(self):
        """Create a fresh processor for each test."""
        self.processor = QueryProcessor()

    def test_normalize_query(self):
        """Test lowercase conversion and whitespace removal."""

        query = "  What   is Artificial Intelligence?  "

        result = self.processor.normalize(query)

        self.assertEqual(
            result,
            "what is artificial intelligence?"
        )

    def test_unicode_normalization(self):
        """Test Unicode compatibility normalisation."""

        query = "  ＶＥＬＯＲＡ   Search  "

        result = self.processor.normalize(query)

        self.assertEqual(result, "velora search")

    def test_extract_terms(self):
        """Test extraction of searchable words."""

        query = "Artificial intelligence, machine learning!"

        result = self.processor.extract_terms(query)

        self.assertEqual(
            result,
            (
                "artificial",
                "intelligence",
                "machine",
                "learning",
            )
        )

    def test_extract_terms_from_empty_query(self):
        """An empty query should produce no terms."""

        result = self.processor.extract_terms("   ")

        self.assertEqual(result, ())

    def test_process_query(self):
        """Test the complete query processing operation."""

        query = "  Best Search Engine  "

        result = self.processor.process(query)

        self.assertIsInstance(result, ProcessedQuery)

        self.assertEqual(
            result.original,
            query
        )

        self.assertEqual(
            result.normalized,
            "best search engine"
        )

        self.assertEqual(
            result.terms,
            ("best", "search", "engine")
        )

        self.assertEqual(result.term_count, 3)

        self.assertFalse(result.is_empty)

    def test_process_empty_query(self):
        """Test processing of an empty search."""

        result = self.processor.process("   ")

        self.assertEqual(result.terms, ())

        self.assertEqual(result.term_count, 0)

        self.assertTrue(result.is_empty)

    def test_invalid_query_type(self):
        """A non-string query should raise TypeError."""

        with self.assertRaises(TypeError):
            self.processor.process(123)

    def test_public_process_query_function(self):
        """Test the public convenience function."""

        result = process_query("Velora Search")

        self.assertEqual(
            result.normalized,
            "velora search"
        )


if __name__ == "__main__":
    unittest.main()
