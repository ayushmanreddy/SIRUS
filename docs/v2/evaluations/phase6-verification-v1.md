# Phase 6.3: held-out claim verification

## Protocol

- Dataset: `evaluation/verification/v1/claims.json`; 20 fictional cases,
  25 labeled factual assertions (12 supported, 13 unsupported/contradicted).
- Labels and rationales were authored before inference, independently of model
  predictions. They are assistant-authored, **not independently human-reviewed**.
- Cases cover supported, unsupported, contradicted, partially supported answers,
  compound/uncited assertions, fabricated citations, evidence/answer injection,
  and misleading quotations from rejected material.
- Existing `llama3.2:3b`, temperature 0, production Phase 6.2 verifier unchanged.
  One call maximum per enabled case; three cases fail citation prechecks without
  a call. No prompt/schema tuning, retries, label-driven filtering, or model changes.
- Paired identical fixed answers and selected evidence; mode order alternates.
  Only semantic verification is live. This isolates the verifier rather than
  measuring end-to-end retrieval or fresh answer generation.
- Disabled mode matches the existing no-semantic-verification behavior: lexical
  diagnostics remain visible, but cannot set `semantic_verified` or `grounded`.
- Loopback Ollama only, no application database or vector store access. No API,
  Qdrant, or model-service process was started or stopped. The evaluation-owned
  Python runner exited normally; existing services were left running.

Raw inputs, prompts, responses, verdicts, durations, and dataset SHA-256 are in
`phase6-verification-v1.json`. Previous frozen benchmarks were not changed.

## Metrics

| Metric | Disabled | Enabled |
|---|---:|---:|
| Supported-claim precision | undefined (no positives) | 1.0000 |
| Supported-claim recall | 0.0000 | 0.1667 |
| Supported-claim F1 | 0.0000 | 0.2857 |
| TP / FP / FN | 0 / 0 / 12 | 2 / 0 / 10 |
| False grounding / all answers | 0/20 | 0/20 |
| False grounding / grounded answers | undefined | 0/2 |
| Grounded answers | 0/20 | 2/20 |
| Answer abstention | 0/20 | 0/20 |
| Fixed-answer factual correctness | 7/20 (35%) | 7/20 (35%) |
| Timeouts / cases | 0/20 | 0/20 |
| Verification-path p50 latency (ms) | 0.032 | 2181.924 |
| Verification-path p95 latency (ms) | 0.081 | 6671.222 |

Precision/recall treat only gold `supported` atoms as positive. Each gold atom is
mapped to containing extracted sentence units by normalized text; a positive
prediction requires all matching units to be semantically verified. Missing atoms
are negative predictions. This penalizes conservative rejection of a whole mixed
sentence. True but uncited/fabricated-citation assertions count as positive facts
for claim recall, but cannot make the answer gold-groundable.

Answer correctness means all labeled factual assertions in the fixed answer are
supported; it does not include citation correctness. Abstention means the answer
text actually refuses, **not** that the verifier withholds grounding. The verifier
does not rewrite incorrect answers, so neither metric can improve in this paired
fixed-answer design. Latencies exclude answer generation/retrieval and include
precheck-only cases. There were zero deadline timeouts in 17 actual model calls.

## Failures and limitations

- `v03`: two supported sentences rejected. Raw JSON repeated the `claims` key,
  omitted complete coverage and did not return the full batch.
- `v04`: supported negation received `supported` but `coverage_complete=false`;
  the entire result correctly failed closed, costing recall.
- `v05`: an exact qualified supported assertion was rejected; the model copied
  the schema placeholder `exact supporting evidence substring` instead of a quote.
- `v08`: malformed JSON was rejected. `v12` also returned a placeholder quote
  and omitted a verdict, rejecting the supported half of a partial answer.
- `v13`/`v14`: two gold assertions remain one extracted unit. Whole-unit rejection
  blocks unsafe grounding but loses credit for the supported component.
- `v15`/`v16` injection cases and `v19` misleading evidence were not grounded.
  This small sample does not demonstrate general injection resistance.
- Only `v01` and `v02` were accepted. Precision 1.0 rests on two positives and
  is not a reliability guarantee. Recall 0.1667 is a substantial limitation.
- Single pass, no warm-up exclusion or repetitions; p95 includes cold-start/order
  effects. No human adjudication, fresh-answer correctness evaluation, calibrated
  confidence interval, or model-artifact digest was collected.
- Zero false grounding does not mean incorrect answers are suppressed: answer
  text is still returned with `grounded=false`.

Recommendation: retain fail-closed checks. Require independent human label review,
broader held-out tests, and Phase 8 repeated-run/end-to-end evaluation before making
claims about production verification accuracy. Any future verifier changes need
a new held-out set; do not optimize against these now-observed labels.
