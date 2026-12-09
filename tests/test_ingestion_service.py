from __future__ import annotations

import pytest

from app.errors import (
    CollectionCompatibilityError,
    DocumentTooLargeToIndexError,
    EmbeddingUnavailableError,
    NoExtractableTextError,
    UnsupportedFileTypeError,
)


def _prepare(container):
    container.audit.initialize()
    container.registry.initialize()
    return container.ingestion_service


@pytest.mark.asyncio
async def test_ingest_text_document_stores_chunks(container):
    service = _prepare(container)
    result = await service.ingest(
        "handbook.txt",
        "text/plain",
        b"Paris is the capital of France. Bread is baked in an oven.",
    )
    assert result.duplicate is False
    assert result.record.chunk_count > 0
    assert result.record.filename == "handbook.txt"
    points = container.vector_store.collections["documents"]["points"]
    assert len(points) == result.record.chunk_count
    payload = next(iter(points.values()))["payload"]
    assert payload["document_id"] == result.record.document_id
    assert payload["source_document"] == "handbook.txt"
    assert payload["chunk_id"]


@pytest.mark.asyncio
async def test_ingest_is_idempotent_for_duplicate_content(container):
    service = _prepare(container)
    data = b"Duplicate content that should only be indexed once."
    first = await service.ingest("a.txt", "text/plain", data)
    second = await service.ingest("b.txt", "text/plain", data)
    assert first.duplicate is False
    assert second.duplicate is True
    assert second.record.document_id == first.record.document_id
    assert len(container.vector_store.collections["documents"]["points"]) == first.record.chunk_count


@pytest.mark.asyncio
async def test_ingest_rejects_unsupported_file(container):
    service = _prepare(container)
    with pytest.raises(UnsupportedFileTypeError):
        await service.ingest("image.png", "image/png", b"not supported")


@pytest.mark.asyncio
async def test_ingest_rejects_empty_document(container):
    service = _prepare(container)
    with pytest.raises(NoExtractableTextError):
        await service.ingest("blank.txt", "text/plain", b"   \n\n   ")


@pytest.mark.asyncio
async def test_ingest_fails_when_embedding_service_is_down(container):
    service = _prepare(container)
    container.embedding_provider.unavailable = True
    with pytest.raises(EmbeddingUnavailableError):
        await service.ingest("doc.txt", "text/plain", b"Some usable content here.")


@pytest.mark.asyncio
async def test_ingest_cleans_up_points_when_upsert_fails(container):
    service = _prepare(container)
    container.vector_store.fail_upsert = True
    with pytest.raises(Exception):
        await service.ingest("doc.txt", "text/plain", b"Some usable content here.")
    assert container.vector_store.deleted_points
    assert container.registry.count() == 0


@pytest.mark.asyncio
async def test_ingest_detects_collection_dimension_mismatch(container):
    service = _prepare(container)
    await container.vector_store.create_collection("documents", 8)
    with pytest.raises(CollectionCompatibilityError):
        await service.ingest("doc.txt", "text/plain", b"Some usable content here.")


@pytest.mark.asyncio
async def test_ingest_detects_embedding_model_change(container):
    service = _prepare(container)
    await container.vector_store.create_collection("documents", container.embedding_provider.dimension)
    container.registry.set_collection_state("documents", "old-model", container.embedding_provider.dimension)
    with pytest.raises(CollectionCompatibilityError):
        await service.ingest("doc.txt", "text/plain", b"Some usable content here.")


@pytest.mark.asyncio
async def test_ingest_enforces_chunk_limit(container):
    service = _prepare(container)
    container.settings.max_chunks_per_document = 1
    with pytest.raises(DocumentTooLargeToIndexError):
        await service.ingest("long.txt", "text/plain", ("word " * 500).encode("utf-8"))


@pytest.mark.asyncio
async def test_structured_ingestion_stores_versioned_hierarchy_metadata(container):
    service = _prepare(container)
    container.settings.structured_processing_enabled = True
    result = await service.ingest("policy.txt", "text/plain", b"# POLICY\n\n" + b"Text. " * 100)
    points = container.vector_store.collections["documents"]["points"]
    payload = next(iter(points.values()))["payload"]
    assert result.record.chunk_count == len(points)
    assert payload["chunking_version"] == "v2-structured"
    assert payload["parent_chunk_id"]
    assert payload["token_count_exact"] is False


@pytest.mark.asyncio
async def test_lexical_failure_rolls_back_registry_vectors_and_allows_retry(container, monkeypatch):
    container.registry.enable_lexical_index = True
    service = _prepare(container)
    container.settings.structured_processing_enabled = True
    original = container.registry.index_lexical_chunks

    def fail_index(*args):
        raise RuntimeError("fts failure")

    monkeypatch.setattr(container.registry, "index_lexical_chunks", fail_index)
    data = b"Structured retry content. " * 30
    with pytest.raises(RuntimeError, match="fts failure"):
        await service.ingest("retry.txt", "text/plain", data)
    assert container.registry.count() == 0
    assert not container.vector_store.collections["documents"]["points"]

    monkeypatch.setattr(container.registry, "index_lexical_chunks", original)
    recovered = await service.ingest("retry.txt", "text/plain", data)
    assert recovered.duplicate is False


@pytest.mark.asyncio
async def test_consistency_diagnostics_reports_orphans_without_repair(container):
    container.registry.enable_lexical_index = True
    service = _prepare(container)
    container.settings.structured_processing_enabled = True
    result = await service.ingest("consistent.txt", "text/plain", b"Consistency check text. " * 30)
    point_id = next(iter(container.vector_store.collections["documents"]["points"]))
    container.vector_store.collections["documents"]["points"].pop(point_id)
    container.vector_store.collections["documents"]["points"]["orphan"] = {
        "vector": [0.0] * container.embedding_provider.dimension,
        "payload": {"chunk_id": "orphan"},
    }
    container.registry.index_lexical_chunks("documents", [{
        "chunk_id": "lexical-orphan", "document_id": "missing", "source_document": "missing.txt",
        "page_number": 1, "chunk_index": 0, "content": "orphan",
    }])

    diagnostics = await service.consistency_diagnostics()
    assert point_id in diagnostics["missing_from_qdrant"]
    assert diagnostics["orphaned_in_qdrant"] == ["orphan"]
    assert diagnostics["orphaned_in_lexical"] == ["lexical-orphan"]
    assert container.registry.get(result.record.document_id) is not None
