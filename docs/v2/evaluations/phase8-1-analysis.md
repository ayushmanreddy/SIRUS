# Phase 8.1: Phase 7.3 Static Analysis

## Failure Categories

| Category | Finding |
|---|---|
| Retrieval | `m03` retrieved one of two required documents in both modes; required-source recall is otherwise complete. |
| Selection | Required sources were selected for 19/20 queries, but chunk duplication and unrelated sources were common. |
| Generation | 9/20 answers failed the span-based correctness check in both modes despite selected required sources. |
| Verification | V1 is intentionally never grounded. V2 grounded 1/20. The raw evaluator did not retain claim verdicts/spans, so the 19 V2 rejections cannot be separated into coverage, provenance, span, semantic, or timeout causes. |

## Metric Audit

The reported irrelevant-second-document rate is `17/20` V1 and `18/20` V2.
Its denominator is all 20 queries because each response selected more than one
unique document. It marks any irrelevant selected source, not the second distinct
source specifically; it includes missing-evidence and single-source queries, and
V1 has no second-document prioritization. It therefore demonstrates broad
over-retrieval, not a causal V2-prioritization regression. Redefine it before
using it as an acceptance metric: answerable multi-source queries only, with the
first additional distinct document scored against required sources.

## Latency

V2 p50/p95 `2593/6690 ms` versus V1 `1569/3310 ms` includes its extra semantic
verification call. V2's slowest cases include distractor `m14` (6840 ms) and
conflict `m20` (6690 ms), indicating model/verification variance beyond query
category. V1 `m01` (7478 ms) is an independent generation outlier.

## Ranked Milestones

1. Correct the selection metric and retain selected-document rank/dedup traces.
2. Retain verifier verdict diagnostics and evaluate grounding failures separately.
3. Use development data to reduce redundant/irrelevant evidence, then freeze new held-out labels.
4. Run repeated paired evaluations with warm-up/order control before latency claims.
