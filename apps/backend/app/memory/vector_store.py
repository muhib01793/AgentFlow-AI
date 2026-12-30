"""ChromaDB vector store manager with strict user-level isolation."""

import hashlib
from pathlib import Path
from typing import Any, Optional
import chromadb
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings

from app.core.config import settings
from app.core.logging import get_logger
from app.services.llm_provider import LLMProviderFactory

logger = get_logger("agentflow.vector_store")


class FallbackHashEmbedding(EmbeddingFunction):
    """Deterministic local embedding fallback when Gemini API key is not configured."""

    def __init__(self, dim: int = 128) -> None:
        self.dim = dim

    @staticmethod
    def name() -> str:
        return "agentflow_fallback_hash"

    def __call__(self, input: Documents) -> Embeddings:
        vectors: Embeddings = []
        for text in input:
            vec = [0.0] * self.dim
            for token in text.lower().split():
                h = int(hashlib.sha256(token.encode("utf-8")).hexdigest(), 16)
                idx = h % self.dim
                vec[idx] += 1.0
            norm = sum(v * v for v in vec) ** 0.5 or 1.0
            vectors.append([v / norm for v in vec])
        return vectors


class GeminiChromaEmbedding(EmbeddingFunction):
    """ChromaDB embedding adapter using Gemini embeddings."""

    def __init__(self, embedder: Any) -> None:
        self._embedder = embedder

    @staticmethod
    def name() -> str:
        return "agentflow_gemini_embedding"

    def __call__(self, input: Documents) -> Embeddings:
        return self._embedder.embed_documents(list(input))


class VectorStoreManager:
    def __init__(self) -> None:
        self._client: Optional[chromadb.ClientAPI] = None

    def get_client(self) -> chromadb.ClientAPI:
        if self._client is not None:
            return self._client

        if settings.CHROMA_URL and settings.CHROMA_URL.startswith("http"):
            try:
                host_port = settings.CHROMA_URL.replace("http://", "").replace("https://", "").split(":")
                host = host_port[0]
                port = int(host_port[1]) if len(host_port) > 1 else 8000
                client = chromadb.HttpClient(host=host, port=port)
                client.heartbeat()
                self._client = client
                logger.info("Connected to ChromaDB server at %s", settings.CHROMA_URL)
                return self._client
            except Exception as exc:
                logger.warning("ChromaDB HTTP unavailable (%s); falling back to PersistentClient", exc)

        persist_path = Path(settings.CHROMA_PERSIST_DIR)
        persist_path.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(persist_path))
        logger.info("Initialized local ChromaDB PersistentClient at %s", persist_path)
        return self._client

    def _get_embedding_fn(self) -> EmbeddingFunction:
        provider = LLMProviderFactory.get_provider()
        if provider.is_configured():
            try:
                embedder = provider.get_embeddings()
                if embedder is not None:
                    return GeminiChromaEmbedding(embedder)
            except Exception as exc:
                logger.warning("Gemini embeddings unavailable (%s); using fallback", exc)
        return FallbackHashEmbedding()

    def get_collection(self, name: str):
        client = self.get_client()
        return client.get_or_create_collection(
            name=name,
            embedding_function=self._get_embedding_fn(),
            metadata={"hnsw:space": "cosine"},
        )

    def upsert_texts(
        self,
        collection_name: str,
        ids: list[str],
        texts: list[str],
        metadatas: list[dict[str, Any]],
    ) -> None:
        if not ids:
            return
        col = self.get_collection(collection_name)
        col.upsert(ids=ids, documents=texts, metadatas=metadatas)

    def query_user_texts(
        self,
        collection_name: str,
        user_id: str,
        query: str,
        top_k: int = 5,
        extra_where: Optional[dict[str, Any]] = None,
    ) -> list[dict[str, Any]]:
        col = self.get_collection(collection_name)
        where_clause: dict[str, Any] = {"user_id": user_id}
        if extra_where:
            where_clause = {"$and": [{"user_id": user_id}, extra_where]}

        count = col.count()
        if count == 0:
            return []

        results = col.query(
            query_texts=[query],
            n_results=min(top_k, count),
            where=where_clause,
        )
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        dists = results.get("distances", [[]])[0]
        ids = results.get("ids", [[]])[0]

        items = []
        for idx, doc in enumerate(docs):
            items.append(
                {
                    "id": ids[idx] if idx < len(ids) else "",
                    "content": doc,
                    "metadata": metas[idx] if idx < len(metas) else {},
                    "distance": dists[idx] if idx < len(dists) else None,
                }
            )
        return items

    def delete_by_metadata(self, collection_name: str, where: dict[str, Any]) -> None:
        col = self.get_collection(collection_name)
        col.delete(where=where)


vector_store = VectorStoreManager()
