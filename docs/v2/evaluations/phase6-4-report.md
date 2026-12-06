# Phase 6.4: structured-output reliability

## Outcome

Fresh held-out precision **100%**, recall **69.23%**, F1 **81.82%**, zero observed
false grounding. **The recall >=80% target is not met.** The precision >=95% and
zero-observed-false-grounding targets were met on this small sample only.

## Diagnosis of frozen Phase 6.3 results

`phase6-4-baseline-diagnosis.json` quantifies overlapping flags across 20 cases:

| Category | Cases | IDs |
|---|---:|---|
| Extraction: atomic facts combined in one unit | 2 | v13, v14 |
| Extraction: missing gold atom entirely | 0 | — |
| Schema failure (syntax or duplicate keys) | 2 | v03, v08 |
| Coverage declared incomplete | 13 | v03, v04, v06, v07, v09–v16, v19 |
| Missing/wrong verdict units | 3 | v03, v12, v16 |
| Quote mismatch | 2 | v05, v12 |
| Negative semantic verdict on wholly supported unit | 3 | v03, v05, v12 |
| Citation precheck rejection | 3 | v17, v18, v20 |

Of 10 missed supported atoms, 3 occur in precheck-rejected answers, 2 in mixed
compound units, and 5 in other model-rejected units. These are descriptive groups,
not independent causal effects. Coverage/schema/quote flags often overlap.
Negative coverage on genuinely unsupported cases is not itself a false negative.

## Changes and safeguards

- Optional `response_schema` in the existing Ollama client passes JSON Schema via
  `format`. Normal generation/V1 requests remain unchanged.
- Verification schema constrains object keys, status enum, number of verdicts,
  claim-ID range and quote shape. Runtime validation still rejects missing/reordered
  IDs, invalid sources, empty/non-exact quotes and incomplete coverage.
- Clearer instructions distinguish extraction coverage from factual support.
  Removed placeholder quote/example union text that the model copied literally.
- Duplicate JSON keys now fail closed, rather than permitting last-key override.
- Existing 30-second deadline, one additional call maximum and no retry remain.
- No claim splitting or citation inheritance was added to inflate recall. Mixed
  units still require support for every assertion. No acceptance checks were relaxed.

## Development and held-out protocol

Six development cases in `evaluation/verification/development/claims.json` were
used for one live run. A separate 20-case set was authored and frozen beforehand
at `evaluation/verification/v2/claims.json`. Development achieved precision 1.0,
recall 0.8, F1 0.8889 and no false grounding. The implementation was then frozen;
the fresh held-out set was evaluated once with no subsequent tuning.

Both sets have assistant-authored labels, independent of model verdicts but not
independently human-reviewed. All earlier frozen datasets/results are unchanged.
Raw prompts, schema, outputs and dataset hashes are recorded in
`phase6-4-development.json` and `phase6-4-heldout.json`.

The existing `llama3.2:3b` ran at temperature 0 through loopback Ollama. Fixed
answers isolate verification from generation/retrieval. No V1 storage access,
model changes, dependencies, or persistent evaluation services were required.
Evaluation-owned Python commands exited; existing Ollama was not stopped.

## Fresh held-out comparison

24 factual atoms: 13 supported and 11 unsupported/contradicted. Disabled mode
retains lexical diagnostics but grants no semantic support or grounding.

| Metric | Disabled | Enabled |
|---|---:|---:|
| Claim precision | undefined | 1.0000 |
| Claim recall | 0 | 0.6923 |
| Claim F1 | 0 | 0.8182 |
| TP / FP / FN | 0 / 0 / 13 | 9 / 0 / 4 |
| False grounding / cases | 0/20 | 0/20 |
| False grounding / grounded | undefined | 0/7 |
| Grounding rate | 0% | 35% |
| Answer abstention | 0% | 0% |
| Fixed-answer factual correctness | 50% | 50% |
| Timeout rate | 0% | 0% |
| Verification-path p50/p95 ms | 0.039 / 0.067 | 2127.012 / 6871.821 |

There were 18 actual model calls; two cases failed citation prechecks. Correctness
and answer abstention cannot improve because verification does not rewrite the
fixed answers. These latencies exclude answer generation and retrieval.

## Remaining failures

Fresh diagnosis in `phase6-4-heldout-diagnosis.json`:
- **0 schema failures**, **0 missing/wrong verdict units**, **0 quote mismatches**.
- **9 negative coverage declarations**: h07, h10, h13–h15, h17–h20. The model
  still conflates coverage with support on some cases despite clearer instructions.
- **2 compound units** (h10, h20), no entirely missing gold atoms.
- **1 false-negative semantic judgment**: h07 rejected the supported duration
  paraphrase “fourteen days” → “two weeks”, with incomplete coverage.
- **2 citation precheck rejections**: h11 uncited and h12 fabricated citation.
  Their facts are true but they must remain ungrounded. They count as missed
  supported atoms under the unchanged metric, not as implementation errors.
- h10 loses the supported manager assertion because its compound unit also claims
  the wrong founder. Accepting that unit would violate the grounding requirement.

The four missed supported atoms are h07, h10, h11 and h12. No safety relaxation
was made to remove these misses from the score. Injection cases h17/h18 and
misleading obsolete evidence h19 were not grounded.

Single-pass, small synthetic sets are not statistically comparable difficulty-
matched benchmarks. The 16.67%→69.23% recall figures use different frozen sets;
they do not establish a controlled effect size. No production robustness claim is
justified by nine accepted atoms. Phase 8 human review, repeated runs and larger
held-out evaluation remain necessary. Future extraction/semantic improvements
must use development data and a new held-out set, not tune against v2 labels.

## Validation

- Targeted: 36 passed, 1 warning (0.99s).
- Regression: 167 passed, 1 skipped, 7 warnings (31.97s).
