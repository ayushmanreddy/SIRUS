# SIRUS

**Local evidence intelligence for private documents.**

A retrieval-augmented generation (RAG) system built around traceable sources, explicit uncertainty and reproducible engineering evaluation. Upload documents, ask questions across your library, and inspect the evidence behind each answer — using local models rather than a hosted inference API.

`Python` · `FastAPI` · `Ollama` · `Qdrant` · `SQLite FTS5` · `216 passing tests`

![SIRUS conversational workspace showing a cited answer and an explicit unverified status](docs/assets/sirus-conversation.png)

*Actual V2 preview running on a local workstation with fictional demonstration documents. Retrieved evidence is not automatically verified.*

> **Release status:** V1 dense retrieval is the stable trusted-local default. V2 is an experimental preview, not a production-ready replacement. Neither mode is approved for public or shared deployment.

## Engineering highlights

| Subsystem | Implementation |
| --- | --- |
| Document ingestion | PDF, TXT and DOCX; native extraction, OCR fallback, bounded uploads and SHA-256 duplicate detection |
| Structured processing | Page-aware chunks, section metadata and stable provenance |
| Hybrid search | Dense vector search and SQLite FTS5 lexical search, combined using reciprocal rank fusion (RRF) |
| Context management | Estimated-token budgets, overlap reduction and citation-preserving evidence selection |
| Claim verification | Structured model verdicts, citation association, exact supporting spans and fail-closed grounding |
| Multi-document reasoning | Evidence grouping, comparison guidance and conservative conflict detection |
| Evaluation | Labeled corpora, retrieval metrics, abstention, correctness, grounding and stage latency |
| Interface | Dependency-free conversational workspace, light/dark appearance, document drawer, inline citations and expandable verification |

## Architecture

```mermaid
flowchart TD
    U[Conversational workspace] --> P[Local HTTP proxy]
    P --> A[FastAPI]
    A --> I[Validated document ingestion]
    I --> E[PDF / TXT / DOCX extraction]
    E --> C[Page-aware or structured chunking]
    C --> M[Ollama embeddings]
    M --> Q[(Qdrant)]
    C --> S[(SQLite registry / optional FTS5)]
    A --> R[Query orchestration]
    R --> D[Dense retrieval]
    Q --> D
    R --> L[Lexical retrieval - V2]
    S --> L
    D --> F[Rank fusion - hybrid mode]
    L --> F
    D -->|V1 dense| B[Evidence selection]
    F --> B
    B --> G[Local answer generation]
    G --> V[Claim and span verification - V2]
    G -->|V1| O[Answer and source references]
    V --> O
    O --> U
```

The application uses explicit Python orchestration rather than a RAG framework. Document identity, embedding compatibility and source provenance are maintained across ingestion and retrieval. V2 adds a separate verification stage; the existence of a citation alone is not sufficient to mark an answer grounded.

### V1 versus V2

| | V1 stable | V2 experimental |
| --- | --- | --- |
| Chunking | Boundary-aware, overlapping | Structure-aware hierarchical |
| Retrieval | Dense | Dense, sparse or hybrid |
| Context | Retrieved passages | Budgeted evidence selection |
| Verification | No semantic grounding claim | Claim-level, fail-closed |
| Deployment | Trusted local | Isolated trusted-local evaluation |

V2 uses separate SQLite databases and Qdrant collections. Do not mix V1 and V2 indexes or embedding models.

## Evaluation results

### Retrieval experiment

On the eight-document, 40-query evaluation corpus, the isolated Phase 4 comparison reported:

| Metric | V2 dense | V2 sparse | V2 hybrid |
| --- | ---: | ---: | ---: |
| Recall@4 | 97.5% | 31.25% | 97.5% |
| MRR | 0.7875 | 0.2250 | 0.8125 |
| nDCG@4 | 0.9120 | 0.3153 | 0.9304 |
| p95 latency | 4.15 s | 1.23 s | 2.47 s |

Hybrid retrieval improved ranking on this corpus without increasing recall. Latency figures are individual experiment observations, not general performance guarantees.

### Repeated end-to-end evaluation

Phase 8.6 used 20 multi-document queries, three repetitions per configuration (180 query executions). The following are the reported aggregate results, including mean per-run p95 latency.

| Metric | V1 dense | V2 baseline | V2 optimized |
| --- | ---: | ---: | ---: |
| Required-source recall | 97.5% | 97.5% | 97.5% |
| Answer correctness | 58.3% | 58.3% | 56.7% |
| Mean p95 latency | 3.94 s | 7.24 s | 8.44 s |

Optimized V2 achieved 81.4% citation coverage, 100% abstention on the labeled abstention cases and 15% answer grounding. These results do **not** establish improved answer correctness or latency over V1. Historical raw records omitted some diagnostics, preventing retrospective measurement of true false-grounding and selection precision.

A later diagnostic run (Phase 8.9) observed equal V2 correctness of 55%, zero observed false grounding under its labeled protocol, and lower p95 latency for optimized V2 than baseline V2 (15.38 s versus 31.71 s). A separate six-case development comparison favored baseline prompt guidance (4/6 grounded versus 3/6). These mixed results do not justify promoting V2 to the stable default.

**Evaluation limitations:** small synthetic corpora, labels not independently human-reviewed, model-dependent verification, variable local latency, and incomplete historical telemetry. Final UI and claim-extraction fixes were regression-tested but the frozen benchmark was not rerun after those fixes.

See [repeated evaluation](docs/v2/evaluations/phase8-6-repeated-report.md), [static audit](docs/v2/evaluations/phase8-7-static-audit.md), [telemetry improvements](docs/v2/evaluations/phase8-8-telemetry.md) and [development progress](docs/v2/PROGRESS.md).

## Quick start

### Requirements

- Python 3.11+ and Ollama; Qdrant locally or Docker Desktop with Compose.
- Model downloads and dependencies require initial network access. EasyOCR may download weights on first use.
- Evaluated workstation: Ryzen 7 7435HS, 16 GB RAM, RTX 3050 with 4 GB VRAM; `llama3.2:3b` and `nomic-embed-text`. This is a tested configuration, not a minimum hardware specification.

### Option A — Docker Compose

```powershell
git clone https://github.com/ayushmanreddy/SIRUS.git
cd SIRUS
Copy-Item .env.example .env
docker compose up --build -d
docker compose --profile setup run --rm ollama-models
Invoke-RestMethod http://127.0.0.1:8000/health/ready
```

Use the example configuration for the stable V1 default. Never commit `.env`. Check the configured model names and allow sufficient disk space for downloads.

### Option B — Native Windows setup

From the repository root:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

Start Ollama in its own terminal if it is not already running. Pull the models:

```powershell
ollama pull llama3.2:3b
ollama pull nomic-embed-text
```

Start Qdrant (or use an existing local instance):

```powershell
docker run --name sirus-qdrant -p 127.0.0.1:6333:6333 -v sirus-qdrant:/qdrant/storage qdrant/qdrant:v1.12.5
```

In the activated Python environment, start the API:

```powershell
$env:DATABASE_URL = 'sqlite:///./data/workbench.db'
$env:LLM_SERVICE_URL = 'http://127.0.0.1:11434'
$env:EMBEDDING_SERVICE_URL = 'http://127.0.0.1:11434'
$env:VECTOR_STORE_URL = 'http://127.0.0.1:6333'
$env:LLM_MODEL = 'llama3.2:3b'
$env:REASONING_MODEL = 'llama3.2:3b'
$env:EMBEDDING_MODEL = 'nomic-embed-text'
$env:STRUCTURED_PROCESSING_ENABLED = 'false'
$env:RETRIEVAL_MODE = 'dense'
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Open the workspace

With the API running, start the website helper in a separate terminal (Python required for either installation option):

```powershell
python .\site\serve.py --backend v1 --port 8080
```

Open [SIRUS](http://127.0.0.1:8080/) or [interactive API documentation](http://127.0.0.1:8000/docs). Upload a PDF, TXT or DOCX and ask a question. The default upload limit is 10 MB.

For a fictional demonstration, use the five numbered documents in `examples/northstar-cold-chain/` and the accompanying `DEMO_QUESTIONS.txt`. Documents are not indexed automatically.

### Experimental V2 preview

Follow the isolated evaluation setup in the [runbook](docs/runbook.md) and [progress log](docs/v2/PROGRESS.md) before starting the preview. The Phase86 lifecycle script requires its documented local prerequisites and configuration; it is not a fresh-install bootstrap script.

Once the corresponding preview APIs are running:

```powershell
python .\site\serve.py --backend v2-baseline --port 8082
# Or, in a separate terminal:
python .\site\serve.py --backend v2-optimized --port 8081
```

The proxy accepts named loopback backends only. Both previews are explicitly marked experimental.

## API at a glance

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/health/live` | Process liveness |
| GET | `/health/ready` | Dependency, model and active-collection readiness |
| GET | `/system/status` | System and model status |
| POST | `/documents/ingest` | Upload and index a document |
| GET | `/documents` | List indexed documents |
| GET | `/documents/{document_id}` | Inspect document metadata |
| POST | `/documents/query` | Retrieve evidence and generate an answer |

```powershell
$body = @{ question = 'What are the key decisions?'; top_k = 4 } | ConvertTo-Json
Invoke-RestMethod -Uri http://127.0.0.1:8000/documents/query `
  -Method Post -ContentType 'application/json' -Body $body
```

Responses distinguish `evidence_retrieved` from `grounded`. Sources include document identity, chunk identity, page, retrieval score and excerpt. TXT/DOCX use page 1; PDF citations preserve physical page metadata. Hybrid rank scores are not probabilities or confidence percentages.

## Testing and reproducibility

```powershell
python -m pytest -q
```

Latest reported checkpoint: **216 passed, 1 skipped, 7 warnings**. Unit/API tests use mocked model and vector-store adapters where appropriate; passing tests do not establish live model accuracy.

```powershell
# Against a running API; this smoke test ingests a test document.
python scripts/e2e_smoke.py --base-url http://127.0.0.1:8000
```

Evaluation scripts, configurations, raw artifacts and reports are retained separately from runtime data. See `evaluation/`, `scripts/`, `configs/` and `docs/v2/evaluations/` for the evaluation workflow.

## Security and known limitations

- Local inference and storage by design; initial model/dependency downloads may access the network. Keep services on loopback and use approved local endpoints.
- No authentication or tenant isolation. Do not expose the API or UI to the public internet or a shared network.
- Demo code execution is disabled by default and is not a production sandbox.
- Retrieved documents may contain prompt injection. Verification does not eliminate this risk.
- V2 exact-span verification is conservative: a single invalid verdict can reject an entire batch. A supported answer may remain unverified.
- Small local models can miss claims, produce invalid quotations or generate incorrect answers. Abstention and grounding are not guaranteed.
- Context budgets use estimated tokens; OCR quality varies. No delete/reindex HTTP endpoint is documented.
- Full browser smoke coverage and production readiness remain unconfirmed.

## Repository map

```text
app/          FastAPI, adapters, extraction, retrieval and orchestration
  documents/  Extraction and document structure
  rag/        Chunking, retrieval, prompts, budgeting and verification
  services/   Ingestion, query and document registry
  ai/         Local embedding and vector-store adapters
site/         Conversational UI and allowlisted local proxy
evaluation/   Labeled evaluation and metrics
configs/      Isolated evaluation configurations
scripts/      Smoke tests, evaluation runners and lifecycle tools
tests/        Unit, API, integration and UI regressions
examples/     Fictional demonstration documents
docs/         Architecture, runbook, development and evaluation reports
```

## Further reading

[Architecture](docs/architecture.md) · [Runbook](docs/runbook.md) · [Learning guide](docs/learning-guide.md) · [Release audit](docs/v2/evaluations/phase9-2-release-audit.md) · [Release preparation](docs/v2/evaluations/phase9-3-release-preparation.md) · [V2 progress](docs/v2/PROGRESS.md)

For the detailed configuration reference and legacy operational examples, see [the previous README](docs/README-legacy.md). Its interface descriptions and some examples are historical; prefer the current README and runbook for release status and security guidance.

## Future work

Independent evaluation labels, larger held-out corpora, more reliable claim verification, lower tail latency, complete browser validation and authenticated deployment. These are proposed directions, not implemented capabilities.
