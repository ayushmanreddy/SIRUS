# SIRUS V2 Phase 0 Audit

## Executive Summary

SIRUS V1 is a local, single-user FastAPI RAG service with bounded ingestion,
OCR fallback, Qdrant dense retrieval, SQLite metadata, and Ollama generation.
It is not yet an evidence intelligence engine: retrieval is dense-only and
generation grounding/citations are prompt-based rather than verified.

## Verified Architecture

`app/api/documents.py` routes uploads and questions to `IngestionService` and
`QueryService`. Ingestion extracts PDF/TXT/DOCX text, chunks per page, embeds
through Ollama, upserts Qdrant, and records SQLite metadata. Query embeds the
question, performs Qdrant cosine retrieval, builds a numbered evidence prompt,
and calls Ollama generation. `site/serve.py` is a separate loopback frontend
proxy.

## Verified Risks

1. Unauthenticated arbitrary Python execution: `app/api/agent.py` and
   `app/sandbox.py`.
2. No authentication; Compose exposes API, Qdrant, and Ollama host ports.
3. `grounded=True` is inferred from generated wording, not claim verification.
4. Query path does not validate active embedding model/dimension/collection.
5. No hybrid retrieval, reranking, context budget, claim/citation validation,
   evaluation framework, or stage-level performance telemetry.
6. Qdrant and SQLite consistency is compensating, not transactional.

## Environment

- `E:\SIRUS`: Git repository, branch `feat/sirus-v2`; untracked `work/` preserved.
- `E:\SIRUS-ENV`: Python 3.11.9 environment.
- `E:\SIRUS-MODELS`: Ollama `llama3.2:3b`, `nomic-embed-text`, and Qdrant data.
- `E:\SIRUS-TEMP`: test temporary storage.
- Host: Ryzen 7 7435HS, 16 GiB RAM, RTX 3050 Laptop GPU with 4 GiB VRAM.
- Qdrant `documents`: 768-dimension cosine collection.

## V2 Direction

Retain FastAPI, SQLite, Qdrant, and Ollama. Add structural extraction,
token/section-aware chunks, SQLite FTS5 BM25 plus dense retrieval and RRF,
optional local reranking, evidence selection/context budgeting, claim/citation
verification, calibrated abstention, evaluation fixtures, and standard-library
timing/telemetry. Avoid additional services unless measurement proves a need.

## Phase 1 Scope

Disable unsafe execution by default, loopback-bind published ports, validate
query compatibility, propagate correlation IDs, add safe stage timings, correct
grounding semantics, add tests, and preserve V1 data/collection/demo.
