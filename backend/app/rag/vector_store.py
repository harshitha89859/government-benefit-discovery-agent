import logging
from pathlib import Path
from typing import Any

import chromadb

from app.core.config import Settings, get_settings
from app.rag.chunking import DocumentChunk
from app.rag.embeddings import EmbeddingService, get_embedding_service

logger = logging.getLogger(__name__)


class SchemeVectorStore:
    """ChromaDB-backed vector store for government scheme chunks and metadata."""

    def __init__(
        self,
        *,
        persist_directory: str | None = None,
        collection_name: str | None = None,
        embedding_service: EmbeddingService | None = None,
        ephemeral: bool = False,
    ) -> None:
        settings: Settings = get_settings()
        self.collection_name = collection_name or settings.CHROMA_COLLECTION_NAME
        self.embedding_service = embedding_service or get_embedding_service()

        if ephemeral:
            self.client = chromadb.EphemeralClient()
        else:
            persist_path = Path(persist_directory or settings.CHROMA_PERSIST_DIRECTORY)
            persist_path.mkdir(parents=True, exist_ok=True)
            self.client = chromadb.PersistentClient(path=str(persist_path))

        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def upsert_chunks(self, chunks: list[DocumentChunk]) -> int:
        if not chunks:
            return 0

        ids = [chunk.chunk_id for chunk in chunks]
        documents = [chunk.text for chunk in chunks]
        metadatas = [chunk.metadata for chunk in chunks]
        embeddings = self.embedding_service.embed_documents(documents)

        self.collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas,
            embeddings=embeddings,
        )
        return len(chunks)

    def delete_by_scheme_id(self, scheme_id: str) -> None:
        try:
            self.collection.delete(where={"scheme_id": scheme_id})
        except Exception as exc:
            logger.debug("No existing Chroma entries deleted for scheme %s: %s", scheme_id, exc)

    def count(self) -> int:
        return self.collection.count()

    def query_similar(
        self,
        *,
        query_text: str,
        top_k: int = 6,
        where_filter: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        total = self.count()
        if total == 0:
            return []

        query_embedding = self.embedding_service.embed_query(query_text)
        n_results = min(max(1, top_k), total)

        query_kwargs: dict[str, Any] = {
            "query_embeddings": [query_embedding],
            "n_results": n_results,
            "include": ["documents", "metadatas", "distances"],
        }
        if where_filter:
            query_kwargs["where"] = where_filter

        try:
            results = self.collection.query(**query_kwargs)
        except Exception as exc:
            logger.warning("Filtered ChromaDB query failed (%s); retrying unfiltered.", exc)
            query_kwargs.pop("where", None)
            results = self.collection.query(**query_kwargs)

        docs = (results.get("documents") or [[]])[0]
        metas = (results.get("metadatas") or [[]])[0]
        dists = (results.get("distances") or [[]])[0]
        ids = (results.get("ids") or [[]])[0]

        hits: list[dict[str, Any]] = []
        for idx, doc_text in enumerate(docs):
            distance = float(dists[idx]) if idx < len(dists) else 1.0
            similarity = max(0.0, min(1.0, 1.0 - distance))
            hits.append(
                {
                    "chunk_id": ids[idx] if idx < len(ids) else "",
                    "content": doc_text,
                    "metadata": metas[idx] if idx < len(metas) else {},
                    "similarity": round(similarity, 4),
                }
            )
        return hits
