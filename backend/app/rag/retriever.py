from typing import Any

from app.rag.vector_store import SchemeVectorStore


class SchemeRAGRetriever:
    """Retrieves semantically relevant scheme chunks with metadata filtering."""

    def __init__(self, vector_store: SchemeVectorStore) -> None:
        self.vector_store = vector_store

    @staticmethod
    def build_where_filter(
        *,
        applicable_state: str | None = None,
        category: str | None = None,
    ) -> dict[str, Any] | None:
        clauses: list[dict[str, Any]] = []
        if applicable_state:
            clauses.append(
                {
                    "$or": [
                        {"applicable_state": applicable_state},
                        {"applicable_state": "All India"},
                    ]
                }
            )
        if category:
            clauses.append({"category": category})

        if not clauses:
            return None
        if len(clauses) == 1:
            return clauses[0]
        return {"$and": clauses}

    def retrieve(
        self,
        *,
        query_text: str,
        top_k: int = 6,
        applicable_state: str | None = None,
        category: str | None = None,
    ) -> list[dict[str, Any]]:
        where_filter = self.build_where_filter(
            applicable_state=applicable_state,
            category=category,
        )
        hits = self.vector_store.query_similar(
            query_text=query_text,
            top_k=top_k,
            where_filter=where_filter,
        )
        # If strict state+category filter yields nothing, broaden to unfiltered semantic search
        if not hits and where_filter is not None:
            hits = self.vector_store.query_similar(
                query_text=query_text,
                top_k=top_k,
                where_filter=None,
            )
        return hits
