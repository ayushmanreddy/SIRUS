# Phase 8.7: Static Audit

| Metric, runs 1/2/3 | V1 | V2 baseline | V2 optimized |
|---|---:|---:|---:|
| Required-source recall | .975/.975/.975 | .975/.975/.975 | .975/.975/.975 |
| Correctness | .50/.65/.60 | .60/.55/.60 | .55/.60/.55 |
| Citation coverage | .583/.738/.650 | .725/.692/.650 | .800/.842/.800 |
| Abstention | .70/.85/.80 | .90/.90/.90 | 1/1/1 |
| Grounding | 0/0/0 | .05/.05/.05 | .15/.15/.15 |
| p50/p95 ms mean | 1745/3937 | 2669/7240 | 2842/8441 |

V2 verification is 36.8% of measured stage mean for baseline and 50.9% for
optimized V2 (1436/2030 ms). Retrieval/selection are 54/1.5 ms or less; model
generation and verification dominate. Nine optimized grounded rows were
span-correct; no grounded row was span-incorrect. This is not a true
false-grounding rate: gold grounding eligibility was not retained. Selection
precision and generation/verification rejection categories are likewise absent
from these raw rows despite runtime diagnostics being available.

Implementation defects: the repeated runner omitted source/claim diagnostics and
cannot substantiate selection precision, false grounding or rejection causes.
Model-limited observations: correctness varies 0.50-0.65 with fixed retrieval;
optimized V2 improves citations/abstention/grounding but not correctness and
regresses p95 versus baseline. Release blockers: incomplete safety telemetry,
missing Phase 8.4 live comparison, and optimized p95/correctness non-improvement.
Acceptable limitations: small synthetic labels, single model, three runs, and V1
intentionally ungrounded behavior.
