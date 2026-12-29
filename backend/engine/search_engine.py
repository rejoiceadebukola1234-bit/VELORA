
"""
Velora Search Engine

Coordinates query processing, database retrieval
and relevance ranking.
"""

import re
from typing import Any

from backend.database.search import search_documents as database_search

from backend.engine.query_processor import process_query

from backend.engine.ranking import rank_documents


MAX_RESULTS_PER_REQUEST = 100
MAX_SEARCH_CANDIDATES = 100


class SearchEngine:
    """
    Main search engine interface.

    Processes queries, retrieves matching documents
    and ranks them by relevance.
    """

    def search(
        self,
        query: str,
        limit: int = 10,
        offset: int = 0,
    ) -> dict[str, Any]:
        """
        Execute a complete search operation.

        Returns the processed query, ranked results
        and basic pagination information.
        """

        # Validate pagination parameters.
        if not isinstance(limit, int) or isinstance(limit, bool):
            raise TypeError("Limit must be an integer.")

        if not isinstance(offset, int) or isinstance(offset, bool):
            raise TypeError("Offset must be an integer.")

        if limit < 1 or limit > MAX_RESULTS_PER_REQUEST:
            raise ValueError(
                f"Limit must be between 1 and "
                f"{MAX_RESULTS_PER_REQUEST}."
            )

        if offset < 0:
            raise ValueError("Offset cannot be negative.")

        # Process the user's search query.
        processed_query = process_query(query)

        # Handle an empty search.
        if processed_query.is_empty:
            return {
                "query": processed_query.original,
                "normalized_query": processed_query.normalized,
                "candidate_count": 0,
                "results": [],
                "limit": limit,
                "offset": offset,
                "has_more_retrieved_results": False,
            }

        # Retrieve matching documents from SQLite FTS5.
        candidates = database_search(
            query=processed_query.normalized,
            limit=MAX_SEARCH_CANDIDATES,
            offset=0,
        )

        # Use the FTS5 snippet as additional text evidence
        # for the initial application-level ranking system.
        ranking_candidates = []

        for candidate in candidates:
            ranking_document = dict(candidate)

            ranking_document["content"] = re.sub(
                r"</?mark>", "", candidate.get("snippet", "")
            )

            ranking_candidates.append(ranking_document)

        # Rank the retrieved documents.
        ranked_documents = rank_documents(
            query_terms=list(processed_query.terms),
            documents=ranking_candidates,
        )

        # Apply pagination after relevance ranking.
        selected_documents = ranked_documents[
            offset:offset + limit
        ]

        results = []

        for ranked_document in selected_documents:
            document = dict(ranked_document.document)

            # Remove the internal content field.
            document.pop("content", None)

            results.append({
                "document": document,
                "score": ranked_document.score,
            })

        return {
            "query": processed_query.original,
            "normalized_query": processed_query.normalized,
            "candidate_count": len(ranked_documents),
            "results": results,
            "limit": limit,
            "offset": offset,
            "has_more_retrieved_results": (
                offset + len(results) < len(ranked_documents)
            ),
        }


# Shared Velora search engine instance.
search_engine = SearchEngine()


def search(
    query: str,
    limit: int = 10,
    offset: int = 0,
) -> dict[str, Any]:
    """Convenient public search function."""

    return search_engine.search(
        query=query,
        limit=limit,
        offset=offset,
    )
