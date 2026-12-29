
"""
Velora Ranking Tests

Tests relevance scoring, title importance,
term coverage and result ordering.
"""

import unittest

from backend.engine.ranking import (
    RankingEngine,
    RankingWeights,
    RankedDocument,
    rank_documents,
)


class TestRankingEngine(unittest.TestCase):
    """Tests for the Velora ranking engine."""

    def setUp(self):
        """Create a fresh ranking engine."""
        self.engine = RankingEngine()

    def test_title_match_receives_higher_score(self):
        """Title matches should carry more weight than content."""

        query_terms = ["python", "programming"]

        title_document = {
            "title": "Python programming",
            "description": "",
            "content": "",
        }

        content_document = {
            "title": "Programming guide",
            "description": "",
            "content": "Python programming tutorial",
        }

        title_score = self.engine.calculate_score(
            query_terms,
            title_document,
        )

        content_score = self.engine.calculate_score(
            query_terms,
            content_document,
        )

        self.assertGreater(title_score, content_score)

    def test_empty_query_returns_zero(self):
        """An empty query should have no relevance score."""

        document = {
            "title": "Python programming",
            "description": "Learn Python",
            "content": "Programming tutorial",
        }

        score = self.engine.calculate_score(
            [],
            document,
        )

        self.assertEqual(score, 0.0)

    def test_document_with_no_matches_scores_zero(self):
        """Documents without matching terms should score zero."""

        document = {
            "title": "Cooking recipes",
            "description": "Food and nutrition",
            "content": "Learn how to prepare meals",
        }

        score = self.engine.calculate_score(
            ["python", "programming"],
            document,
        )

        self.assertEqual(score, 0.0)

    def test_term_coverage_affects_score(self):
        """Matching more unique query terms should improve coverage."""

        partial_document = {
            "title": "Python guide",
            "description": "",
            "content": "",
        }

        complete_document = {
            "title": "Python programming guide",
            "description": "",
            "content": "",
        }

        partial_score = self.engine.calculate_score(
            ["python", "programming"],
            partial_document,
        )

        complete_score = self.engine.calculate_score(
            ["python", "programming"],
            complete_document,
        )

        self.assertGreater(complete_score, partial_score)

    def test_rank_documents_orders_by_score(self):
        """Documents should be sorted from highest to lowest score."""

        documents = [
            {
                "title": "Cooking recipes",
                "description": "",
                "content": "Learn cooking",
            },
            {
                "title": "Python programming",
                "description": "Python development",
                "content": "Programming tutorials",
            },
            {
                "title": "Python guide",
                "description": "",
                "content": "Introduction to programming",
            },
        ]

        results = self.engine.rank(
            ["python", "programming"],
            documents,
        )

        self.assertEqual(len(results), 3)

        scores = [result.score for result in results]

        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_ranked_document_structure(self):
        """Each result should contain a document and a score."""

        document = {
            "title": "Python programming",
            "description": "",
            "content": "Learn Python",
        }

        results = self.engine.rank(
            ["python"],
            [document],
        )

        self.assertIsInstance(results[0], RankedDocument)

        self.assertEqual(results[0].document, document)

        self.assertIsInstance(results[0].score, float)

    def test_custom_ranking_weights(self):
        """Custom weights should change the scoring behaviour."""

        custom_weights = RankingWeights(
            title_match=10.0,
            description_match=2.0,
            content_match=1.0,
            term_coverage=4.0,
        )

        custom_engine = RankingEngine(custom_weights)

        document = {
            "title": "Python",
            "description": "",
            "content": "",
        }

        score = custom_engine.calculate_score(
            ["python"],
            document,
        )

        self.assertEqual(score, 14.0)

    def test_public_rank_documents_function(self):
        """Test the public ranking convenience function."""

        document = {
            "title": "Velora search engine",
            "description": "Information discovery",
            "content": "Search technology",
        }

        results = rank_documents(
            ["velora", "search"],
            [document],
        )

        self.assertEqual(len(results), 1)

        self.assertIsInstance(results[0], RankedDocument)


if __name__ == "__main__":
    unittest.main()
