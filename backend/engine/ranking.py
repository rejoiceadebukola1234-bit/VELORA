
"""
Velora Ranking Engine

Calculates relevance scores for search documents.
"""

import re

from dataclasses import dataclass


@dataclass(frozen=True)
class RankingWeights:
    """Controls the importance of ranking factors."""

    title_match: float = 5.0
    description_match: float = 2.0
    content_match: float = 1.0
    term_coverage: float = 4.0


@dataclass(frozen=True)
class RankedDocument:
    """A document with its calculated relevance score."""

    document: dict
    score: float


class RankingEngine:
    """Calculates document relevance scores."""

    def __init__(
        self,
        weights: RankingWeights | None = None,
    ):
        self.weights = weights or RankingWeights()

    @staticmethod
    def tokenize(text: str) -> list[str]:
        """Extract searchable words from text."""

        return re.findall(
            r"[^\W_]+",
            text.lower(),
            flags=re.UNICODE,
        )

    def calculate_score(
        self,
        query_terms: list[str],
        document: dict,
    ) -> float:
        """
        Calculate a relevance score using title,
        description, content and term coverage.
        """

        if not query_terms:
            return 0.0

        title = self.tokenize(document.get("title", ""))

        description = self.tokenize(
            document.get("description", "")
        )

        content = self.tokenize(document.get("content", ""))

        title_frequency = sum(
            title.count(term) for term in query_terms
        )

        description_frequency = sum(
            description.count(term) for term in query_terms
        )

        content_frequency = sum(
            content.count(term) for term in query_terms
        )

        matched_terms = sum(
            1
            for term in set(query_terms)
            if term in title
            or term in description
            or term in content
        )

        coverage = matched_terms / len(set(query_terms))

        score = (
            title_frequency * self.weights.title_match
            + description_frequency
            * self.weights.description_match
            + content_frequency * self.weights.content_match
            + coverage * self.weights.term_coverage
        )

        return round(score, 4)

    def rank(
        self,
        query_terms: list[str],
        documents: list[dict],
    ) -> list[RankedDocument]:
        """Rank documents from highest to lowest relevance."""

        ranked_documents = [
            RankedDocument(
                document=document,
                score=self.calculate_score(
                    query_terms,
                    document,
                ),
            )
            for document in documents
        ]

        return sorted(
            ranked_documents,
            key=lambda result: result.score,
            reverse=True,
        )


ranking_engine = RankingEngine()


def rank_documents(
    query_terms: list[str],
    documents: list[dict],
) -> list[RankedDocument]:
    """Convenient function for ranking search results."""

    return ranking_engine.rank(query_terms, documents)
