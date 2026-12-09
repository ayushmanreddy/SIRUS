# Phase 8.6: Repeated Evaluation Blocked

Health and tracked ownership were verified for manually managed loopback services:
V1 dense at `127.0.0.1:8000` (`evaluation_phase7_v1_dense`) and optimized V2
hybrid at `127.0.0.1:8001` (`evaluation_phase7_v2_hybrid`). Both reported ready
database, vector store, embedding and answer-model checks.

No pre-optimization V2 endpoint was available: `127.0.0.1:8002` refused the
connection. The Phase 8.4 baseline prompt configuration is likewise not exposed
by the running API. A two-way or synthesized comparison would not satisfy the
required identical three-way conditions, three repeated runs, resource profile,
or baseline/revised development comparison. No query, inference, benchmark,
service lifecycle, artifact, model or label was changed.

Required manual prerequisite: expose an isolated pre-optimization V2 API on a
distinct loopback port and collection, then verify its health/configuration before
running all three configurations in controlled repeated order.

## Current Readiness

All three manually managed configurations now pass health checks and tracked
ownership validation. Ollama returned HTTP 200; V1 (`8000`) and optimized V2
(`8001`) report the same existing answer/embedding models, and baseline V2
(`8002`) reports both recovered feature switches disabled.

The existing evaluator ingests its corpus each invocation. It cannot perform
three query-only repetitions after a single seed, so repeated invocation would
mutate later repetitions with additional registry/vector entries. Service restart,
collection reset and lifecycle actions are prohibited for this task. No benchmark,
development comparison, resource sample or inference was run rather than produce
invalid variability, correctness or profiling results. A query-only repeated-run
evaluator (seed once, then execute ordered passes) is required before Phase 8.6
can proceed under the current lifecycle constraint.

## Seed-Once Runner

`scripts/evaluate_multidocument_repeated.py` now separates `seed` from immutable
`query` mode. A seed manifest records dataset/document SHA-256 values, logical
document IDs, collection, models, feature switches, document count and Qdrant
point count. Query mode verifies all of those before and after each repetition
and never calls ingestion.

Pre-seed validation blocked execution: `evaluation_phase7_v1_dense` already has
20 points but no manifest proving its corpus fingerprint; the baseline collection
does not exist. With no reset or service lifecycle action permitted, reseeding V1
would mix corpus states and fabricate comparability. No collection was modified,
no inference ran, and no result artifact was written.
