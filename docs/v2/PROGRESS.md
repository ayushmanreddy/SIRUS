# SIRUS V2 Progress

## Completed

- Phase 0 audit approved and captured in `docs/v2/AUDIT.md`.
- V1 architecture, hardware, local models, Qdrant storage, Git state, security
  risks, and test posture were verified.
- Phase 1 implemented: code execution defaults to disabled, Compose services
  publish only on loopback, query compatibility checks reject model/dimension
  mismatches, correlation IDs flow through ingestion/query audit events, and
  stage timing uses redacted metadata only.
- `grounded` now represents verified claim support, not mere retrieval. V1
  returns `evidence_retrieved` separately and keeps `grounded=false` until a
  Phase 2 verifier exists.
- Phase 2 evaluation baseline implemented: versioned V1 corpus contains eight
  fictional documents and 40 labeled queries across semantic, identifier,
  numerical, multi-document, conflicting-evidence, and unanswerable cases.
- Pure metric implementations and correctness tests cover Recall@K,
  Precision@K, MRR, nDCG@K, citation validity, abstention accuracy, and p50/p95
  latency. The dense-only live runner requires explicit isolated-stack opt-in.
- Ollama was repaired from the official Winget distribution without changing
  `E:\SIRUS-MODELS\Ollama` (still 2.136 GiB). The reinstall restored
  `lib\ollama\llama-server.exe`; direct embedding and `llama3.2:3b`
  generation both return HTTP 200.
- Phase 2.1 isolated live baseline completed against `evaluation_dense_v1`:
  Recall@4 `0.975`, Precision@4 `0.25`, MRR `0.7625`, nDCG@4 `0.893522`,
  citation validity `1.0`, abstention accuracy `0.9`, and p50/p95 latency
  `1705.764/2998.45 ms`. Raw per-query results, model names, hardware, config,
  and Git revision are retained in `docs/v2/evaluations/dense-v1-live.json`.
- Phase 3 added opt-in structured processing while preserving V1 defaults and
  collections. PDF/TXT page text (including OCR fallback) is conservatively
  segmented into headings, paragraphs, lists, and pipe-delimited tables; DOCX
  paragraphs/tables receive the same provenance representation.
- V2 child chunks include deterministic IDs, parent IDs, section paths, page and
  character offsets, `v2-structured` metadata, and explicitly estimated rather
  than exact token counts. Isolated configuration is in
  `configs/v2-structured-evaluation.env.example`.
- Frozen 40-query V2 dense-only benchmark completed: 45 chunks indexed in
  3761.591 ms; Recall@4 `0.975`, Precision@4 `0.25`, MRR `0.7875`, nDCG@4
  `0.911975`, citation validity `1.0`, abstention accuracy `0.9`, and p50/p95
  `1563.541/2396.386 ms`. Versus V1, MRR and nDCG improved; other quality
  metrics were unchanged, while latency improved. Results are retained in
  `docs/v2/evaluations/dense-v2-structured.json`.
- Phase 4.1 added opt-in SQLite FTS5 storage for structured/V2 chunk payloads.
  Lexical rows preserve chunk/document IDs, page/chunk provenance, collection
  isolation, and document filters. Parameter-bound searches return no results
  for malformed FTS syntax; V1 registry initialization remains unchanged.
- Phase 4.2 added configurable dense, sparse, and hybrid retrieval. Hybrid
  uses deterministic rank-only reciprocal-rank fusion with candidate and rank
  constants; it never compares BM25 values with cosine scores. Stable chunk IDs
  deduplicate candidates while preserving document filters and provenance.
- Phase 4.3 added read-only chunk-ID reconciliation across the document registry,
  optional FTS5 index, and Qdrant. Ingestion now rolls back both vectors and
  registry metadata when lexical indexing fails; lexical retries replace matching
  chunk rows instead of duplicating them. No diagnostic performs repairs.
- Phase 4.4 completed on a new loopback-only Qdrant 1.12.5 runtime with
  isolated `E:\SIRUS-TEMP` storage and the frozen 40-query corpus (45 chunks,
  `top_k=4`, `nomic-embed-text`, `llama3.2:3b`). Dense: Recall `0.975`,
  Precision `0.25`, MRR `0.7875`, nDCG `0.911975`, abstention `0.9`, p50/p95
  `1594.702/4145.31 ms`. Sparse: `0.3125`, `0.05625`, `0.225`, `0.315329`,
  `0.3`, `59.833/1232.749 ms`. Hybrid RRF: `0.975`, `0.25`, `0.8125`,
  `0.930429`, `0.9`, `1510.544/2468.247 ms`. Hybrid is recommended for
  structured/V2 retrieval; dense remains the default for V1 compatibility.
- Phase 5.1 added model-context budget settings with reserves for system,
  question, generation, and evidence framing. Structured processing defaults to
  hybrid retrieval while V1 remains dense. Relevance-ordered evidence selection
  uses explicitly estimated (not exact) token counts, removes overlapping chunks,
  retains original citation IDs/provenance, and safely omits oversized evidence.
- Phase 5.2 accounts for actual citation/source/chunk prompt framing plus system,
  question, and generation reservations. Selected evidence alone is returned for
  prompting and citations. Empty, oversized, overlapping, and conflicting inputs
  are covered. Frozen-corpus hybrid comparison retained all four sources/query:
  budgeted versus unbudgeted estimated context `1715.275/1715.275`, abstention
  `0.9/0.9`, answer-span correctness `0.600/0.650`, and p50/p95
  `1562.746/2814.058` versus `1439.572/2366.413 ms`. The corpus does not exceed
  the default budget, so it cannot demonstrate token savings; generation variance
  prevents attributing the 0.05 correctness difference to budgeting.

## Current Milestone

Phase 6.4 implementation/evaluation completed; recall acceptance target remains
unmet. Added schema-constrained Ollama verification, clarified coverage semantics,
and reject duplicate JSON keys. Provenance/exact-span/coverage checks, fail-closed
handling and one additional call maximum remain intact; V1 generation is unchanged.
Separate six-case development run: precision/recall `1.0/0.8`. Fresh 20-case
held-out run (24 atoms): precision/recall/F1 `1.0/0.6923/0.8182`, 9 TP/0 FP/4 FN,
zero observed false grounding (0/20), p50/p95 `2127.012/6871.821 ms`, no timeouts.
No held-out tuning. Full diagnosis, raw runs and limitations are recorded in
`docs/v2/evaluations/phase6-4-*`. Baseline overlapping failure flags: extraction
compound units 2, schema 2, incomplete coverage 13, missing/wrong verdict units 3,
quote mismatch 2, false-negative semantic verdict 3, citation prechecks 3.
Fresh held-out: schema/quote/missing-verdict failures 0; incomplete coverage 9,
compound units 2, semantic false negative 1, citation prechecks 2. Remaining misses
are a duration paraphrase, a mixed compound unit and two invalid/absent citations.

Phase 6.3: isolated live, paired fixed-answer verification evaluation completed.
New pre-labeled challenge set: 20 cases / 25 factual assertions; assistant-authored
before inference, independently of model verdicts (not human-reviewed). Existing
`llama3.2:3b` only; production verifier and previous frozen benchmarks unchanged.
Enabled precision/recall/F1: `1.0/0.1667/0.2857` (2 TP, 0 FP, 10 FN); disabled:
`undefined/0/0` because it cannot grant semantic support. False grounding `0/20`
in both modes, enabled grounding `2/20`. Both answer abstention `0`, fixed-answer
correctness `0.35`, timeout rate `0`. Enabled p50/p95 verification-path latency
`2181.924/6671.222 ms`; disabled `0.032/0.081 ms`.
Raw prompts/verdicts, dataset hash, definitions, failure examples and limitations:
`docs/v2/evaluations/phase6-verification-v1.{json,md}`. Low recall reflects coverage,
schema and quote failures. This is not end-to-end generated-answer evaluation.
No service processes were started; the evaluation runner exited normally.

Phase 6.2: Batched semantic verification implemented for structured/V2 answers.
The existing answer model receives the full answer, numbered claim units and
selected evidence in at most one additional call (30-second deadline, no retry).
Strict verdict structure, complete unit coverage, valid cited source IDs and
nonempty exact supporting substrings are required. All units must be semantically
supported before `grounded=true`; invalid output, missing claims, uncited claims,
contradictions and timeouts fail closed. Exact quotes are exposed per claim.
V1 retains its single-call behavior and `grounded=false`. Rejected verification
does not rewrite the generated answer; it returns ungrounded diagnostics.

Limitations: extraction remains sentence-level; the verifier must assess every
assertion in compound units and report missing coverage. Entailment and injection
resistance depend on the existing model, not substring matching. Exact-span checks
prove quote origin, not factual support. Phase 6.3 supplies an initial small live
sample; broad accuracy and injection robustness remain unestablished. Provenance validation
is against selected-source metadata, not independent registry authentication.

## Architectural Decisions

- Preserve V1 data, `documents` collection, models, and untracked `work/`.
- Keep FastAPI, SQLite, Qdrant, and Ollama; add no dependencies in Phase 1.
- Treat retrieved evidence and verified claim support as distinct states.
- Use standard-library timing and redacted structured audit metadata.

## Pending

- Phase 8: Phase 5 context stress benchmarks exceeding the default budget,
  including overlap/conflict-heavy evidence and evidence-retention measurements.
- Phase 8: repeated-run evaluation with controlled warm-up/order to quantify
  answer and latency variance; current single-run differences are inconclusive.
- Phase 8: independently human-reviewed verification labels, repeated held-out
  semantic evaluation and end-to-end generated-answer correctness measurement.
- Run isolated dense, sparse, and hybrid frozen-corpus benchmarks with identical
  top_k=4, then compare results by query category.

## Test Results

- Baseline: `107 passed, 1 skipped, 7 warnings` in 46.71s.
- Targeted Phase 1: `40 passed, 1 warning` in 6.89s.
- Full Phase 1: `111 passed, 1 skipped, 7 warnings` in 49.77s.
- Targeted Phase 2: `4 passed, 1 warning` in 0.12s.
- Full Phase 2: `115 passed, 1 skipped, 7 warnings` in 25.83s.
- Post-repair evaluation metric regression: `5 passed, 1 warning` in 0.06s.
- Targeted Phase 3: `34 passed, 1 warning` in 2.93s.
- Full Phase 3: `121 passed, 1 skipped, 7 warnings` in 44.70s.
- Targeted Phase 4.1: `17 passed, 1 warning` in 1.53s.
- Targeted Phase 4.2: `20 passed, 1 warning` in 0.77s.
- Phase 4.3 targeted tests could not run: `pytest` and `py` are unavailable in
  this checkout's PATH; no dependencies were installed.
- Targeted Phase 4.3: `30 passed, 1 warning` in 2.36s, using
  `E:\SIRUS-ENV\Scripts\python.exe -m pytest`; rollback, retry recovery, and
  orphan diagnostics passed.
- Full Phase 4.3 regression: `129 passed, 1 skipped, 7 warnings` in 23.68s.
- Phase 4.4 lexical-query normalization: `17 passed, 1 warning` in 1.10s.
- Full Phase 4.4 regression: `130 passed, 1 skipped, 7 warnings` in 26.01s.
- Targeted Phase 5.1: `21 passed, 1 warning` in 2.15s.
- Full Phase 5.1: `133 passed, 1 skipped, 7 warnings` in 23.80s.
- Targeted Phase 5.2: `40 passed, 1 warning` in 4.78s.
- Full Phase 5.2: `135 passed, 1 skipped, 7 warnings` in 25.59s.
- Targeted Phase 6.1: `32 passed, 1 warning` in 7.21s.
- Full Phase 6.1: `137 passed, 1 skipped, 7 warnings` in 40.59s.
- Targeted Phase 6.2: `55 passed, 1 warning` in 7.06s.
- Full Phase 6.2: `160 passed, 1 skipped, 7 warnings` in 29.63s.
- Targeted Phase 6.3: `27 passed, 1 warning` in 0.92s.
- Full Phase 6.3: `162 passed, 1 skipped, 7 warnings` in 31.13s.
- Targeted Phase 6.4: `36 passed, 1 warning` in 0.99s.
- Full Phase 6.4: `167 passed, 1 skipped, 7 warnings` in 31.97s.
- Warnings are third-party Starlette/EasyOCR/PyTorch deprecations and CPU
  pin-memory behavior; no test failures occurred.
- Embedding runtime diagnosis confirmed Ollama 0.40.21 cannot launch
  `nomic-embed-text`: its log reports `llama-server.exe` is absent from all
  configured runner paths. The 137M F16 model is installed, available RAM is
  about 7.3 GiB, and the RTX 3050 has about 3.1 GiB free VRAM; this is an
  incomplete/corrupt Ollama runtime, not a model or SIRUS configuration issue.

## Exact Next Action

Review Phase 6.4's unmet 80% recall target. Any further improvements require
development cases and a new held-out evaluation; preserve existing frozen labels.
