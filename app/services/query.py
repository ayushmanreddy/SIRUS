from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field

from app.ai._vector_store import VectorStoreInterface
from app.audit import AuditStore
from app.config import Settings
from app.errors import (
    CollectionCompatibilityError,
    CollectionNotFoundError,
    DocumentNotFoundError,
    VectorStoreUnavailableError,
)
from app.llm_client import ModelUnavailableError, OllamaClient
from app.rag.prompts import NO_EVIDENCE_ANSWER, build_rag_prompt, is_insufficient_answer
from app.rag.context_budget import select_evidence, unbudgeted_evidence_selection
from app.rag.retrieval import RetrievalService, RetrievedChunk
from app.rag.verification import ClaimVerification, verify_claims, verify_semantically
from app.services.document_registry import DocumentRegistry

logger = logging.getLogger("sirus.services.query")


@dataclass
class QueryResult:
    answer: str
    sources: list[RetrievedChunk]
    model: str
    grounded: bool
    evidence_retrieved: bool
    context_tokens_estimated: int = 0
    context_token_count_exact: bool = False
    claims: list[ClaimVerification] = field(default_factory=list)
    evidence_trace: list[dict] = field(default_factory=list)
    timings_ms: dict[str, float] = field(default_factory=dict)


class QueryService:
    """Retrieval + grounded generation orchestration."""

    def __init__(
        self,
        settings: Settings,
        registry: DocumentRegistry,
        retrieval: RetrievalService,
        vector_store: VectorStoreInterface,
        llm_client: OllamaClient,
        audit: AuditStore,
    ) -> None:
        self._settings = settings
        self._registry = registry
        self._retrieval = retrieval
        self._vector_store = vector_store
        self._llm = llm_client
        self._audit = audit

    async def answer(
        self,
        question: str,
        *,
        top_k: int | None = None,
        document_id: str | None = None,
        correlation_id: str | None = None,
    ) -> QueryResult:
        question = question.strip()
        model = self._settings.answer_model
        started_at = time.perf_counter()

        if document_id:
            record = await asyncio.to_thread(self._registry.get, document_id)
            registry_count = await asyncio.to_thread(self._registry.count)
            # An empty registry may indicate legacy vectors created before the
            # registry existed; allow filtering those by their Qdrant payload.
            if record is None and registry_count > 0:
                raise DocumentNotFoundError(f"Document '{document_id}' is not indexed.")
            if record is not None and record.collection_name != self._settings.qdrant_collection:
                raise CollectionCompatibilityError(
                    f"Document '{document_id}' belongs to collection '{record.collection_name}', not the active collection."
                )

        if not await self._has_indexed_documents():
            return QueryResult(
                answer=NO_EVIDENCE_ANSWER,
                sources=[],
                model=model,
                grounded=False,
                evidence_retrieved=False,
            )

        compatibility_started_at = time.perf_counter()
        await self._ensure_query_compatible()
        self._record_timing(correlation_id, "compatibility", compatibility_started_at)
        retrieval_started_at = time.perf_counter()
        sources = await self._retrieval.retrieve(
            question,
            top_k=top_k,
            document_id=document_id,
        )
        self._record_timing(correlation_id, "retrieval", retrieval_started_at)
        timings_ms = {"retrieval": round((time.perf_counter() - retrieval_started_at) * 1000, 3)}
        selection_started_at = time.perf_counter()
        selection = (
            select_evidence(question, sources, model_context_tokens=self._settings.answer_model_context_tokens, system_reserve_tokens=self._settings.context_system_reserve_tokens, question_reserve_tokens=self._settings.context_question_reserve_tokens, generation_reserve_tokens=self._settings.context_generation_reserve_tokens, evidence_overhead_tokens=self._settings.context_evidence_overhead_tokens, organize=self._settings.structured_processing_enabled, diversify_documents=self._settings.structured_processing_enabled, relevance_aware_diversification=self._settings.structured_processing_enabled and self._settings.relevance_aware_diversification)
            if self._settings.context_budget_enabled
            else unbudgeted_evidence_selection(question, sources, model_context_tokens=self._settings.answer_model_context_tokens, system_reserve_tokens=self._settings.context_system_reserve_tokens, question_reserve_tokens=self._settings.context_question_reserve_tokens, generation_reserve_tokens=self._settings.context_generation_reserve_tokens, evidence_overhead_tokens=self._settings.context_evidence_overhead_tokens, organize=self._settings.structured_processing_enabled)
        )
        timings_ms["selection"] = round((time.perf_counter() - selection_started_at) * 1000, 3)
        self._record_timing(correlation_id, "selection", selection_started_at)
        sources = selection.chunks
        if not sources:
            return QueryResult(
                answer=NO_EVIDENCE_ANSWER,
                sources=[],
                model=model,
                grounded=False,
                evidence_retrieved=False,
            )

        system_prompt, user_prompt = build_rag_prompt(question, sources, organize=self._settings.structured_processing_enabled, atomic_guidance=self._settings.atomic_claim_guidance)
        generation_started_at = time.perf_counter()
        try:
            generated = await self._llm.generate(
                model,
                user_prompt,
                system=system_prompt,
                temperature=self._settings.llm_temperature,
            )
        except ModelUnavailableError:
            logger.error("Answer generation failed because the LLM service is unavailable.")
            raise
        self._record_timing(correlation_id, "generation", generation_started_at)
        timings_ms["generation"] = round((time.perf_counter() - generation_started_at) * 1000, 3)

        answer = generated.strip()
        if answer.upper().startswith("ANSWER:"):
            answer = answer[len("ANSWER:") :].strip()

        evidence_retrieved = True
        if is_insufficient_answer(answer):
            answer = NO_EVIDENCE_ANSWER
        claims = verify_claims(answer, sources)

        grounded = False
        if self._settings.structured_processing_enabled and answer != NO_EVIDENCE_ANSWER:
            verification_started_at = time.perf_counter()
            claims = await verify_semantically(answer, sources, claims, self._llm, model)
            timings_ms["verification"] = round((time.perf_counter() - verification_started_at) * 1000, 3)
            self._record_timing(correlation_id, "verification", verification_started_at)
            grounded = bool(claims) and all(c.semantic_verified and c.status == "supported" for c in claims)

        self._audit.record(
            "document.question_answered",
            correlation_id,
            {
                "source_count": len(sources),
                "grounded": grounded,
                "evidence_retrieved": evidence_retrieved,
                "model": model,
                "context_tokens_estimated": selection.estimated_total_tokens,
                "context_token_count_exact": selection.token_count_exact,
                "claim_statuses": {status: sum(claim.status == status for claim in claims) for status in ("supported", "unsupported", "contradicted", "unverifiable")},
                "selection": selection.decisions,
                "verification_rejections": {reason: sum(claim.verification_rejection == reason for claim in claims) for reason in sorted({claim.verification_rejection for claim in claims if claim.verification_rejection})},
                "timings_ms": timings_ms,
            },
        )
        self._record_timing(correlation_id, "total", started_at)
        return QueryResult(
            answer=answer,
            sources=sources,
            model=model,
            grounded=grounded,
            evidence_retrieved=evidence_retrieved,
            context_tokens_estimated=selection.estimated_total_tokens,
            context_token_count_exact=selection.token_count_exact,
            claims=claims,
            evidence_trace=selection.decisions,
            timings_ms=timings_ms,
        )

    async def _ensure_query_compatible(self) -> None:
        collection = self._settings.qdrant_collection
        try:
            info = await self._vector_store.get_collection_info(collection)
        except CollectionNotFoundError:
            return

        from app.ai.vector_store_qdrant import QdrantClient

        model_name, dimension = await self._retrieval.embedding_identity()
        existing_dimension = QdrantClient.vector_size_from_info(info)
        if existing_dimension is not None and existing_dimension != dimension:
            raise CollectionCompatibilityError(
                f"Collection '{collection}' stores {existing_dimension}-dimensional vectors, "
                f"but embedding model '{model_name}' returns {dimension}."
            )
        state = await asyncio.to_thread(self._registry.get_collection_state, collection)
        if state is not None and (
            state.embedding_model != model_name or state.embedding_dimension != dimension
        ):
            raise CollectionCompatibilityError(
                f"Collection '{collection}' was built with embedding model '{state.embedding_model}' "
                f"({state.embedding_dimension} dimensions), but the configured model is "
                f"'{model_name}' ({dimension} dimensions)."
            )

    def _record_timing(self, correlation_id: str | None, stage: str, started_at: float) -> None:
        self._audit.record(
            "document.query_timing",
            correlation_id,
            {"stage": stage, "duration_ms": round((time.perf_counter() - started_at) * 1000, 3)},
        )

    async def _has_indexed_documents(self) -> bool:
        if await asyncio.to_thread(self._registry.count) > 0:
            return True
        try:
            info = await self._vector_store.get_collection_info(self._settings.qdrant_collection)
        except CollectionNotFoundError:
            return False
        except Exception as error:  # noqa: BLE001 - normalized to a safe dependency error
            logger.error("Could not inspect the vector collection: %s", error)
            raise VectorStoreUnavailableError() from error

        from app.ai.vector_store_qdrant import QdrantClient

        point_count = QdrantClient.point_count_from_info(info)
        return point_count is None or point_count > 0
