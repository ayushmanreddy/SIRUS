# Phase 7.3: Multi-Document Benchmark

`evaluation/multidocument/v1/queries.json` is a separate frozen 20-query label
set. It covers comparisons, synthesis, conflicting sources, missing and partial
evidence, and distractor-prone single-source questions using the existing
fictional V1 corpus.

`scripts/evaluate_multidocument.py` is an explicit-opt-in paired evaluator for
isolated V1 dense and V2 hybrid API endpoints. It records required-source recall,
answer correctness, citation coverage, conflict handling, abstention, grounding,
second-document irrelevant-evidence rate, p50/p95 latency, and raw answers.

## Paired Run

The manually launched isolated services passed health checks before the run. Raw
results: `multidocument-v1-paired.json`. V1 dense versus V2 hybrid:

| Metric | V1 dense | V2 hybrid |
|---|---:|---:|
| Required-source recall | 0.975 | 0.975 |
| Answer correctness | 0.550 | 0.550 |
| Citation coverage | 0.650 | 0.725 |
| Conflict handling | 0.667 | 1.000 |
| Abstention accuracy | 0.800 | 0.900 |
| Grounding rate | 0.000 | 0.050 |
| Second-document irrelevant rate | 0.850 | 0.900 |
| p50/p95 latency (ms) | 1569.026/3310.101 | 2593.263/6689.902 |

This is a single run of a small assistant-authored synthetic set. V2 includes
structured processing and semantic verification, so latency is not retrieval-only.
The higher V2 irrelevant-second-document rate needs diagnosis on development data;
no tuning was performed. Existing frozen benchmarks, models and labels were not
modified. Services were manually owned and intentionally left running.
