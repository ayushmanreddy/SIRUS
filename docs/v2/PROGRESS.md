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

Phase 8.1 static analysis of frozen Phase 7.3 artifacts completed without
inference. One required-source retrieval miss (`m03`) explains the aggregate
`0.975`; 9/20 span-correctness failures otherwise occurred with required sources
selected. V2 grounding was `1/20`, but retained raw results lack claim-verdict
diagnostics, preventing causal verifier attribution. The `0.85/0.90`
irrelevant-second-document values use all 20 queries and any irrelevant source,
so they show over-retrieval rather than a causal prioritization effect. Ranked
follow-ups and latency analysis: `docs/v2/evaluations/phase8-1-analysis.md`.

Phase 8.2 adds metadata-only candidate/selection/rejection traces, separate
retrieval/selection/generation/verification timings, and claim-level verifier
rejection categories. Future multi-document runs rename the broad metric to
`irrelevant_selected_source_rate` and separately measure
`second_document_selection_irrelevant_rate` only when an answerable multi-source
query selects a second distinct document. Existing frozen artifacts remain
unchanged. Targeted diagnostics: `63 passed`; metric-definition regression: `2
passed`; full regression: `179 passed, 1 skipped, 7 warnings` in 25.19s.

Phase 8.3 added separate development-only evidence-selection cases and
relevance-aware V2 diversification. Against the prior rule, development
selection precision/required-source recall/context tokens improved from
`0.667/0.875/39.5` to `0.917/1.000/35.0`. It preserves lexically relevant
conflicting sources and provenance while rejecting non-overlapping distractors;
paraphrase risk remains documented in `phase8-3-selection-development.md`.
Targeted/full regression: `20 passed` / `181 passed, 1 skipped, 7 warnings` in
22.85s.

Phase 8.4 added six separate generation/verification development cases and
V2-only atomic-claim guidance: one factual claim per sentence, immediate
citations, no mixed-source compounds, and cautious duration/quantity paraphrases.
The strict verifier now explicitly recognizes conventional duration equivalence
without relaxing exact spans, provenance, fail-closed handling, or its one-call
limit. Phase 8.2 rejection categories remain available. Manually managed
services were offline, so the existing-model baseline/revised comparison is
blocked rather than inferred; frozen benchmarks and V1 remain unchanged. Details:
`docs/v2/evaluations/phase8-4-generation-development.md`. Targeted/full tests:
`43 passed` / `183 passed, 1 skipped, 7 warnings` in 25.15s.

Phase 8.5 added deterministic stress coverage for oversized/overflow context,
duplicate/conflicting evidence, lexical paraphrases, malformed verifier output
and timeouts; all preserve provenance and fail closed. Offline 500-candidate
selection smoke profile: 16 selected/484 rejected, 2707 estimated tokens,
232.255 ms and 170,368 traced Python bytes. Phase 8.6 live profiling protocol:
`docs/v2/evaluations/phase8-5-stress.md`. Targeted/full regression: `50 passed`
/ `189 passed, 1 skipped, 7 warnings` in 26.67s.

Phase 8.6 evaluation is blocked rather than partially run. Manually managed V1
dense (`8000`) and optimized V2 hybrid (`8001`) passed health/ownership checks,
but no pre-optimization V2 endpoint exists on `8002`; the Phase 8.4 baseline
prompt is not exposed either. The required identical three-way, three-run
comparison and profiling therefore cannot be reported without a manually exposed
isolated baseline. No inference or artifacts changed. Details:
`docs/v2/evaluations/phase8-6-blocked.md`.
Prerequisites are now prepared: exact pre-optimization V2 is recovered by
disabling only preserved Phase 8.3/8.4 branches, with isolated baseline API
`8002`, database and collection lifecycle support. It remains unlaunched by this
task; three-way evaluation still requires manual startup and health verification.
Matrix and comparability controls: `phase8-6-baseline-preparation.md`.
Targeted/full configuration regression: `23 passed` / `191 passed, 1 skipped, 7
warnings` in 27.15s.
Phase 8.6 lifecycle fix: stop-mode custom `$pid` was renamed to
`$targetProcessId` to avoid the PowerShell 5.1 automatic-variable collision.
Atomic state persistence and PID/start-time ownership checks remain intact; an
actual PowerShell 5.1 disposable-process regression passed (`4 passed`).
State deserialization now flattens the PowerShell 5.1 `ConvertFrom-Json` array
before iteration and rejects non-scalar PID/timestamp fields. Actual disposable
zero/one/multiple/partial-mismatch coverage passed (`7 passed`) without touching
evaluation services.
Phase 8.6 readiness recheck: all three APIs, Ollama and tracked ownership are
healthy; baseline flags are exact. Execution remains blocked because the current
evaluator re-ingests on every run, contaminating required repetitions, while this
task prohibits reset/restart lifecycle actions. No inference or profiling was run.
The required seed-once/query-only runner is documented in `phase8-6-blocked.md`.
The runner is now implemented with manifest/fingerprint/index guards, but the
first pre-seed check found 20 unmanifested V1 points and no baseline collection.
Reseeding would mix corpus states, so Phase 8.6 remains correctly blocked without
mutation. Deterministic runner regression passed (`1 passed`).
Fresh Phase 8.6 namespaces were verified unused (`404`) and configured in
`configs/phase8-6-evaluation.json`: distinct `phase86-*` SQLite databases and
`evaluation_phase86_*` collections for V1, recovered baseline and optimized V2.
Applying them requires manual API restart, so this task stopped before seeding;
commands and safeguards are in `phase8-6-manual-restart.md`.
Lifecycle now supports `-EvaluationProfile phase86`, reads the fresh namespace
JSON automatically, atomically tracks Qdrant plus three APIs, and validates each
API's collection and recovered feature switches. Status correctly rejects the
currently running Phase 7 namespaces (`v1_dense/v2_baseline/v2_optimized=False`);
PowerShell 5.1 configuration/lifecycle tests passed (`9 passed`).
Phase 8.6 completed on fresh manifest-verified namespaces: three sequential
query-only repetitions per V1/baseline/optimized configuration retained recall
`0.975`; optimized V2 improved citation coverage/abstention/grounding to
`0.814/1.0/0.15` but had lower correctness (`0.567`) and higher latency variance.
Raw manifests/results and limitations, including unavailable false-grounding,
selection-precision and Phase 8.4 development comparison, are in
`phase8-6-repeated-report.md` and `phase86-*-{manifest,repeated}.json`.
Phase 8.7 static audit confirms recall was invariant (`.975`) across all runs;
optimized V2 improved citation coverage/abstention/grounding but not correctness
and increased p95. Verification consumed 36.8% (baseline) to 50.9% (optimized)
of measured stage time. The repeated raw results omitted selected-source,
eligibility and claim-rejection records, blocking true selection-precision,
false-grounding and failure-cause metrics. Release blockers and acceptable
limitations: `docs/v2/evaluations/phase8-7-static-audit.md`.
Phase 8.8 fixes future repeated-evaluator telemetry: manifests bind independent
grounding labels; rows retain source eligibility, metadata-only selection traces,
claim verdict/rejection categories and stage timings. Selection precision and
false-grounding denominators are explicit. Existing artifacts remain frozen;
fixed-evidence Phase 8.4 cases are ready for a manual comparison. Details:
`phase8-8-telemetry.md`. Targeted/full regression: `58 passed` / `199 passed, 1
skipped, 7 warnings` in 57.31s.
Phase 8.9 validated legacy manifests without reseeding and completed the
fixed-evidence Phase 8.4 comparison: baseline/revised grounding `4/6` versus
`3/6`, no atomic-count improvement, and `coverage_incomplete` on the semantic
paraphrase in both modes. The V1 query-only diagnostic then received HTTP 503
despite ready health, so no retry or partial three-way metrics were produced.
Release blockers and raw development output: `phase8-9-static-audit.md` and
`phase89-generation-development.json`.
Phase 8.10 root cause confirmed from V1 logs: Qdrant reset the active-collection
request (`GET /collections/evaluation_phase86_v1_dense`) after eight successes;
the query normalized it to `VectorStoreUnavailableError`/503 while readiness
only probed `/healthz`. Readiness now probes the active collection whenever the
registry has documents, so it degrades before this known query-path failure.
Manual Phase86 API restart is required to load the fix. Targeted/full regression:
`31 passed` / `200 passed, 1 skipped, 7 warnings` in 68.18s.
Phase 8.9 resumed after the Phase 8.10 fix: tracked ownership, active collections
and 20/45/45 point counts matched all frozen manifests before query-only work.
One diagnostic repetition per V1/baseline/optimized completed without reseeding or
HTTP 503. All retained recall `.975` and selection precision `.611111`; correctness
was `.45/.55/.55`, false grounding `0/0/0`, and p50/p95 latency ms
`2893/11125`, `11792/31708`, `5291/15375`. V1 has no verifier categories;
baseline/optimized recorded `precheck_provenance` `42/30` and `invalid_span`
`6/8`. Raw diagnostics are retained in `E:\SIRUS-TEMP\phase89-*-diagnostic.json`.
Recommend optimized V2 as the release default (equal correctness, higher grounding,
and lower latency than baseline); retain V1 dense for compatibility.
Phase 9.1 integrated the served dependency-free knowledge-desk UI with the existing
V1/V2 query contract. It now separates retrieved evidence from claim verification,
shows document/page/passage citations, verified/partial/unverified claim states,
conflicts, and explicit HTTP 503 degraded-service responses. V1 remains compatible:
retrieved but unverified evidence is never presented as grounded. No engine, model,
dependency, or service changes occurred. UI contract regression: `3 passed`;
targeted UI/API: `25 passed`; full regression: `203 passed, 1 skipped, 7 warnings`
in 49.70s. Static proxy compile and Node inline-script syntax checks passed; no
frontend build exists or was required.
Phase 9.2 release audit: no critical finding or tracked/history secret pattern was
found. Fixed two release blockers: alternate local UIs no longer fetch Google Fonts,
and Phase 7/8.6 evaluation profiles cannot concurrently claim Qdrant's shared port.
Public/shared deployment remains **no-go** because APIs are unauthenticated and the
opt-in code executor is only a demo sandbox; V2-default release is also **no-go**
because its evidence/recommendations remain contradictory and incomplete. The Phase
8.9 optimized-V2 recommendation is superseded: use V1 dense for a trusted-local
release after committing the reviewed worktree. Audit and browser checklist:
`docs/v2/evaluations/phase9-2-release-audit.md`. Targeted security/lifecycle/UI
regression: `37 passed`; full regression: `205 passed, 1 skipped, 7 warnings` in
50.71s.
Phase 9.3 release preparation documents V1 dense as the stable trusted-local
default and V2 as an isolated experimental preview. README, architecture and
runbook now distinguish retrieved evidence from verified claims, correct stale V1
grounding/font statements, specify safe configuration boundaries and link the
release audit. `phase9-3-release-preparation.md` records all Phase 8.6/8.9
measurements and contradictions, hardware/reproduction commands, draft release
notes, browser smoke instructions and intended-release-file categories. Diff review
passed `git diff --check`; no services, inference, commits, tags or remotes used.
Phase 9.4 removes the V2 browser-validation blocker. `site/serve.py` now accepts
only named loopback backends: V1 (`8000`, default), V2 baseline (`8002`) or V2
optimized (`8001`), with independent UI ports. The primary UI reads and displays
the active proxy configuration and labels V2 experimental. Proxy configuration,
invalid-target and UI compatibility regressions passed (`9 passed`); no service
was launched. Full regression: `210 passed, 1 skipped, 7 warnings` in 47.26s.
Phase 9.4 browser-response diagnostic confirmed that trailing citation lists are
not lost: `[1], [2], [3]` associate with the same bulleted claim. The failure was
an uncited colon-terminated structural introduction, which made the whole strict
batch fail `precheck_provenance`. The parser now excludes only defined non-factual
introductions; factual uncited claims still fail closed. The observed form is an
offline regression fixture. Hybrid UI values now say `retrieval score`, not a
misleading percent match. Targeted/full regression: `35 passed` / `212 passed, 1
skipped, 7 warnings` in 48.74s; frozen benchmarks unchanged.
Runtime retest isolated the remaining exact lead-in: `Here are the most important
points summarized from the provided evidence:` was not in the narrow introduction
allowlist. The tracked Phase86 Python APIs are launched from `E:\SIRUS` with the
expected collections/features, so this was current parser behavior, not stale code
or lost citations. Exact whitespace/bullet runtime-path coverage now reaches the
semantic verifier with `[1], [2], [3]` and `[2], [3]`; targeted/full regression:
`39 passed` / `213 passed, 1 skipped, 7 warnings` in 45.95s. No service action,
inference, or frozen artifact change occurred.
Follow-up invalid-span audit found no parser, citation mapping, truncation or
normalization defect. The verifier sends full selected chunk content with the
original citation IDs; retained diagnostics intentionally omit raw verifier JSON
and quotes. `invalid_span` means a model verdict used a citation outside its claim
or a non-verbatim quote, and the strict batch rule then rejects every claim. No
patch was justified; exact-span and fail-closed behavior remain unchanged.
Final V2 experimental-preview checkpoint records only observed browser outcomes:
the structural introduction no longer blocks verification and hybrid values display
as retrieval scores; the five factual claims then fail batch-wide `invalid_span`.
No raw verifier quotes are retained, and no implementation defect was confirmed.
Untested smoke checks remain explicitly unpassed. `git diff --check` and sensitive
data review passed; V1-only trusted-local release remains conditional pending full
worktree review/commit. Details: `phase9-4-preview-checkpoint.md`.

Phase 9.5 redesigns the primary static local UI into a responsive conversational
workspace without changing API contracts or adding dependencies. It has a
collapsible navigation, document drawer/upload flow, floating composer, optional
technical inspector, expandable claim verification, and source anchors. Markdown
is rendered through DOM nodes and `textContent` only; inline citation links target
the corresponding evidence cards. Verification warnings remain visible by default.
Static UI regressions cover safe Markdown/citation wiring, document upload controls,
responsive navigation hooks, and optional inspector/verification controls. Python
test execution uses the documented `E:\SIRUS-ENV\Scripts\python.exe` interpreter:
targeted UI regression `9 passed`; full regression `216 passed, 1 skipped, 7
warnings` in 34.79s. Node validated the primary UI inline script syntax. No
dependencies were installed.
Final approval validation reran the targeted UI suite (`9 passed`), all inline
scripts (`2` syntax-valid), and the full suite (`216 passed, 1 skipped, 7
third-party warnings`) in 67.72s. Citation links now assign matching source
fragment IDs, expand their local evidence panel, and scroll to the selected
source without changing API calls or rendering untrusted HTML.
Phase 9.6 adds cross-platform CI coverage. Only the four Windows PowerShell 5.1
lifecycle runtime cases skip outside Windows; static script assertions still run on
Linux. The Windows job validates the actual Windows PowerShell 5.1 executable
before running the lifecycle module. Local targeted/full regression with
`E:\SIRUS-ENV\Scripts\python.exe`: `8 passed` / `216 passed, 1 skipped, 7
warnings`; workflow YAML parses successfully.

Phase 7.3 added the separately frozen `multidocument-v1` benchmark (20 queries:
comparison, synthesis, conflicts, missing/partial evidence, and distractors) and
an opt-in paired V1-dense/V2-hybrid evaluator. It records required-source recall,
answer correctness, citation coverage, conflict handling, abstention, grounding,
second-document irrelevant-evidence rate, p50/p95 latency, and raw answers. No
implementation tuning occurred. Limitations:
`docs/v2/evaluations/multidocument-v1-report.md`.
The completed paired isolated run retained required-source recall/answer
correctness at `0.975/0.550` for V1 dense and V2 hybrid. V2 improved citation
coverage (`0.725` vs `0.650`), conflict handling (`1.0` vs `0.6667`), abstention
(`0.9` vs `0.8`) and grounding (`0.05` vs `0.0`), while increasing p50/p95
latency (`2593.263/6689.902` vs `1569.026/3310.101` ms) and irrelevant second
document rate (`0.90` vs `0.85`). Raw results and limitations are retained in
`docs/v2/evaluations/multidocument-v1-paired.json` and `multidocument-v1-report.md`.
Manually owned services passed health checks and were intentionally not stopped.
Manual isolated-stack lifecycle is now `scripts/phase7-evaluation.ps1
start|status|stop`; it tracks process IDs/start times, uses loopback-only Phase 7
databases and collections, retains logs under `E:\SIRUS-TEMP`, and stops only
recorded process trees. State is atomically persisted after each successful launch
and retained until every recorded process termination is verified.

Phase 7.2 implemented evidence-aware comparison and synthesis for structured/V2
queries. The prompt requires per-source citations for comparisons, retains marked
conflicts as unresolved, and explicitly identifies partial evidence. V2 context
selection now deterministically retains a second available document before further
same-document chunks. Semantic verification requires a supporting exact span from
every cited source. V1 prompt/selection behavior and the one additional-call limit
remain unchanged. No live inference or benchmarks ran.

Phase 7.1 implemented deterministic cross-document evidence organization for
structured/V2 queries. Selected evidence is grouped in prompt order by document,
section and page/chunk provenance; normalized duplicates and conservative numeric
or negation conflicts are marked for comparison/synthesis. Citation IDs, selected
evidence, context-budget enforcement and the single strict verification call are
preserved. V1 retains its original prompt and selection path. No inference or
benchmarks ran. Deterministic cross-document, conflict, missing-evidence and
budget tests passed.

Phase 6.5 evaluation-integrity audit completed from the saved Phase 6.4
held-out artifact, without inference or changes to frozen labels/artifacts.
Semantic support precision/recall/F1: `1.0000/0.6923/0.8182` (TP/FP/FN/TN
`9/0/4/11`). Grounding eligibility: `1.0000/0.8750/0.9333` (`7/0/1/12`), so
the 80% grounding-recall target is met. Phase 7 is ready to begin; the lower
semantic-support recall and unreviewed labels remain Phase 8 limitations. Audit:
`docs/v2/evaluations/phase6-5-integrity-audit.md`.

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
- Targeted Phase 6.5 audit: `30 passed, 1 warning` in 1.05s.
- Full Phase 6.5 regression: `168 passed, 1 skipped, 7 warnings` in 73.83s.
- Targeted Phase 7.1: `46 passed, 1 warning` in 3.47s.
- Full Phase 7.1 regression: `172 passed, 1 skipped, 7 warnings` in 40.05s.
- Targeted Phase 7.2: `46 passed, 1 warning` in 3.34s.
- Full Phase 7.2 regression: `175 passed, 1 skipped, 7 warnings` in 30.40s.
- Phase 7.3 benchmark regression: `176 passed, 1 skipped, 7 warnings` in 31.84s.
- Warnings are third-party Starlette/EasyOCR/PyTorch deprecations and CPU
  pin-memory behavior; no test failures occurred.
- Embedding runtime diagnosis confirmed Ollama 0.40.21 cannot launch
  `nomic-embed-text`: its log reports `llama-server.exe` is absent from all
  configured runner paths. The 137M F16 model is installed, available RAM is
  about 7.3 GiB, and the RTX 3050 has about 3.1 GiB free VRAM; this is an
  incomplete/corrupt Ollama runtime, not a model or SIRUS configuration issue.

## Exact Next Action

Run the Phase 7.3 paired benchmark only with approved isolated V1-dense and
V2-hybrid endpoints. Any semantic-verification improvements require development
cases and a new held-out evaluation; preserve existing frozen labels.
