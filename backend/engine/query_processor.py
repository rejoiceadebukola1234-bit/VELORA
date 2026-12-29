
"""
Velora Query Processor

Cleans, normalises and analyses user search queries.
"""

import re
import unicodedata

from dataclasses import dataclass


@dataclass(frozen=True)
class ProcessedQuery:
    """Structured representation of a processed query."""

    original: str
    normalized: str
    terms: tuple[str, ...]
    term_count: int
    is_empty: bool


class QueryProcessor:
    """Processes search queries before retrieval."""

    def normalize(self, query: str) -> str:
        """
        Normalise a query by removing unnecessary
        whitespace and standardising Unicode text.
        """

        if not isinstance(query, str):
            raise TypeError("Search query must be a string.")

        query = unicodedata.normalize("NFKC", query)

        query = query.strip().lower()

        query = re.sub(r"\s+", " ", query)

        return query

    def extract_terms(self, query: str) -> tuple[str, ...]:
        """Extract individual searchable terms."""

        normalized = self.normalize(query)

        terms = re.findall(
            r"[^\W_]+",
            normalized,
            flags=re.UNICODE,
        )

        return tuple(terms)

    def process(self, query: str) -> ProcessedQuery:
        """
        Process a complete search query and return
        its structured representation.
        """

        normalized = self.normalize(query)

        terms = self.extract_terms(normalized)

        return ProcessedQuery(
            original=query,
            normalized=normalized,
            terms=terms,
            term_count=len(terms),
            is_empty=len(terms) == 0,
        )


# Shared query processor instance.
query_processor = QueryProcessor()


def process_query(query: str) -> ProcessedQuery:
    """Convenient function for processing search queries."""

    return query_processor.process(query)
