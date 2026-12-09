# Phase 8.6 Repeated Query-Only Evaluation

Fresh Phase 8.6 namespaces were seeded once with manifests, then each
configuration ran three sequential query-only passes. Manifests verified corpus
hashes, model/features and Qdrant point counts before and after every pass.

| Metric (mean across 3 runs) | V1 dense | V2 baseline | V2 optimized |
|---|---:|---:|---:|
| Required-source recall | 0.975 | 0.975 | 0.975 |
| Answer correctness | 0.583 | 0.583 | 0.567 |
| Citation coverage | 0.657 | 0.689 | 0.814 |
| Abstention accuracy | 0.783 | 0.900 | 1.000 |
| Grounding rate | 0.000 | 0.050 | 0.150 |
| Mean p50/p95 latency (ms) | 1745/3937 | 2669/7240 | 2842/8442 |

Stage mean latency (ms): V1 retrieval/selection/generation `49.8/0.3/1933.9`;
baseline V2 `54.5/1.3/2414.6/1435.9` including verification; optimized V2
`54.2/1.5/1903.6/2030.5`. V1 correctness ranged 0.50-0.65; baseline 0.55-0.60;
optimized 0.55-0.60. V1 p95 ranged 2911-5426 ms; baseline 6878-7516; optimized
7973-8677, so latency variance remains material.

A post-run snapshot found Qdrant working set 143.9 MB and 7.36 s accumulated CPU;
three API Python children used about 12.5 MB each. RTX 3050 reported 3752/4096 MB
VRAM and 16% utilization. These are snapshots, not per-run attribution.

False-grounding and selection-precision are not derivable from this runner's raw
rows because it does not retain answer/source eligibility labels. The separate
Phase 8.4 fixed-evidence development comparison was not run; this is a reporting
gap, not evidence of no regression. Frozen artifacts were unchanged.
