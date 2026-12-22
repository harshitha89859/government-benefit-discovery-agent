import hashlib
import logging
import math
import re
from functools import lru_cache

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


class LocalHashEmbeddings:
    """
    Deterministic lightweight embedding generator for offline/test environments
    when external embedding model downloads or API credentials are unavailable.
    """

    def __init__(self, dimensions: int = 384) -> None:
        self.dimensions = dimensions

    def _embed_single(self, text: str) -> list[float]:
        vec = [0.0] * self.dimensions
        tokens = re.findall(r"[a-z0-9]+", text.lower())
        if not tokens:
            vec[0] = 1.0
            return vec

        # Unigram + bigram hashing for meaningful lexical overlap in offline mode
        features = list(tokens) + [
            f"{tokens[i]}_{tokens[i + 1]}" for i in range(len(tokens) - 1)
        ]
        for token in features:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:4], "big") % self.dimensions
            sign = 1.0 if (digest[4] % 2 == 0) else -1.0
            vec[idx] += sign

        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_single(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed_single(text)


class SentenceTransformerAdapter:
    """LangChain-compatible adapter around SentenceTransformers."""

    def __init__(self, model_name: str) -> None:
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(model_name, local_files_only=False)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors = self.model.encode(texts, normalize_embeddings=True)
        return [vec.tolist() for vec in vectors]

    def embed_query(self, text: str) -> list[float]:
        vector = self.model.encode([text], normalize_embeddings=True)[0]
        return vector.tolist()


class EmbeddingService:
    """
    Provider-independent embedding wrapper supporting SentenceTransformers,
    Google Gemini, OpenAI, and deterministic local fallback.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._provider = self._build_provider()

    def _build_provider(self):
        provider = self.settings.EMBEDDING_PROVIDER.lower().strip()
        if provider == "local_hash":
            return LocalHashEmbeddings()

        if provider == "gemini" and self.settings.LLM_API_KEY:
            from langchain_google_genai import GoogleGenerativeAIEmbeddings

            return GoogleGenerativeAIEmbeddings(
                model=self.settings.EMBEDDING_MODEL or "models/embedding-001",
                google_api_key=self.settings.LLM_API_KEY,
            )

        if provider == "openai" and self.settings.LLM_API_KEY:
            from langchain_openai import OpenAIEmbeddings

            return OpenAIEmbeddings(
                model=self.settings.EMBEDDING_MODEL or "text-embedding-3-small",
                api_key=self.settings.LLM_API_KEY,
            )

        if provider == "sentence_transformers":
            try:
                return SentenceTransformerAdapter(self.settings.EMBEDDING_MODEL)
            except Exception as exc:
                logger.warning(
                    "SentenceTransformer model '%s' unavailable (%s); falling back to LocalHashEmbeddings.",
                    self.settings.EMBEDDING_MODEL,
                    exc,
                )
                return LocalHashEmbeddings()

        logger.info("Using LocalHashEmbeddings fallback (provider=%s).", provider)
        return LocalHashEmbeddings()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        return self._provider.embed_documents(texts)

    def embed_query(self, text: str) -> list[float]:
        return self._provider.embed_query(text)


@lru_cache
def get_embedding_service() -> EmbeddingService:
    """Return cached EmbeddingService instance."""
    return EmbeddingService()
