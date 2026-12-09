from __future__ import annotations

import logging
from dataclasses import dataclass

from app.ai._embedding import EmbeddingProvider
from app.ai._vector_store import VectorStoreInterface
from app.errors import CollectionNotFoundError
from app.services.document_registry import DocumentRegistry

logger = logging.getLogger("sirus.rag.retrieval")


@dataclass(frozen=True)
class RetrievedChunk:
    citation_id: int
    document_id: str
    document_name: str
    chunk_id: str
    page_number: int | None
    chunk_index: int | None
    content: str
    score: float
    section_path: tuple[str, ...] = ()


class RetrievalService:
    """Embed a question, search Qdrant, and return traceable chunks.

    This class depends only on the embedding and vector-store abstractions, so
    retrieval can be tested without an LLM or HTTP routes.
    """

    def __init__(
        self,
        embedding_provider: EmbeddingProvider,
        vector_store: VectorStoreInterface,
        collection_name: str,
        default_top_k: int = 4,
        score_threshold: float = 0.0,
        registry: DocumentRegistry | None = None,
        mode: str = "dense",
        candidate_limit: int = 20,
        rrf_rank_constant: int = 60,
    ) -> None:
        self._embedding = embedding_provider
        self._vector_store = vector_store
        self._collection = collection_name
        self._default_top_k = default_top_k
        self._score_threshold = score_threshold
        self._registry = registry
        self._mode = mode
        self._candidate_limit = candidate_limit
        self._rrf_rank_constant = rrf_rank_constant

    async def retrieve(
        self,
        question: str,
        *,
        top_k: int | None = None,
        document_id: str | None = None,
        score_threshold: float | None = None,
    ) -> list[RetrievedChunk]:
        if self._mode == "sparse":
            return self._sparse(question, top_k or self._default_top_k, document_id)
        if self._mode == "hybrid":
            dense = await self._dense(question, self._candidate_limit, document_id, score_threshold)
            sparse = self._sparse(question, self._candidate_limit, document_id)
            return self._fuse(dense, sparse, top_k or self._default_top_k)
        return await self._dense(question, top_k, document_id, score_threshold)

    async def _dense(
        self,
        question: str,
        top_k: int | None,
        document_id: str | None,
        score_threshold: float | None,
    ) -> list[RetrievedChunk]:
        if not question or not question.strip():
            return []

        limit = top_k or self._default_top_k
        threshold = self._score_threshold if score_threshold is None else score_threshold

        query_vector = await self._embedding.embed(question.strip())
        filter_metadata = {"document_id": document_id} if document_id else None

        try:
            results = await self._vector_store.similarity_search(
                collection_name=self._collection,
                query_vector=query_vector,
                top_k=limit,
                filter_metadata=filter_metadata,
            )
        except CollectionNotFoundError:
            logger.info("Vector collection '%s' does not exist yet; no evidence retrieved.", self._collection)
            return []

        chunks: list[RetrievedChunk] = []
        for result in results:
            if result.score < threshold:
                continue
            metadata = result.metadata
            if not metadata.content.strip():
                continue
            chunks.append(
                RetrievedChunk(
                    citation_id=len(chunks) + 1,
                    document_id=metadata.document_id or "",
                    document_name=metadata.source_document or "unknown",
                    chunk_id=metadata.chunk_id or result.vector_id,
                    page_number=metadata.page_number,
                    chunk_index=metadata.chunk_index,
                    content=metadata.content,
                    score=round(float(result.score), 6),
                    section_path=tuple(metadata.extra.get("section_path", [])),
                )
            )

        chunks.sort(key=lambda item: item.score, reverse=True)
        # Re-number after sorting so citation [n] matches response order.
        chunks = [
            RetrievedChunk(
                citation_id=index,
                document_id=item.document_id,
                document_name=item.document_name,
                chunk_id=item.chunk_id,
                page_number=item.page_number,
                chunk_index=item.chunk_index,
                content=item.content,
                score=item.score,
                section_path=item.section_path,
            )
            for index, item in enumerate(chunks, start=1)
        ]
        logger.info(
            "Retrieved %s chunk(s) above threshold %.3f for query (document filter=%s)",
            len(chunks),
            threshold,
            document_id or "none",
        )
        return chunks

    def _sparse(self, question: str, limit: int, document_id: str | None) -> list[RetrievedChunk]:
        if not question or not question.strip() or self._registry is None:
            return []
        rows = self._registry.lexical_search(question, self._collection, limit, document_id)
        return [
            RetrievedChunk(index, row["document_id"], row["source_document"], row["chunk_id"], row["page_number"], row["chunk_index"], row["content"], round(1 / index, 6))
            for index, row in enumerate(rows, start=1)
        ]

    def _fuse(self, dense: list[RetrievedChunk], sparse: list[RetrievedChunk], limit: int) -> list[RetrievedChunk]:
        fused: dict[str, tuple[RetrievedChunk, float]] = {}
        for ranking in (dense, sparse):
            for rank, chunk in enumerate(ranking, start=1):
                prior = fused.get(chunk.chunk_id)
                score = (prior[1] if prior else 0.0) + 1.0 / (self._rrf_rank_constant + rank)
                fused[chunk.chunk_id] = (chunk, score)
        ordered = sorted(fused.values(), key=lambda item: (-item[1], item[0].chunk_id))[:limit]
        return [
            RetrievedChunk(index, chunk.document_id, chunk.document_name, chunk.chunk_id, chunk.page_number, chunk.chunk_index, chunk.content, round(score, 6), chunk.section_path)
            for index, (chunk, score) in enumerate(ordered, start=1)
        ]

    async def embedding_identity(self) -> tuple[str, int]:
        """Return the active embedding identity for collection compatibility checks."""
        return await self._embedding.get_model_name(), await self._embedding.get_dimension()
