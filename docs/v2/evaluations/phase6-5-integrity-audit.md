# Phase 6.5: Evaluation Integrity Audit

## Scope

Static audit only: no live inference, benchmark mutation, model change, or new
dependency. The frozen held-out dataset and recorded Phase 6.4 results are
preserved.

## Finding and correction

Semantic support and grounding eligibility measure different things. A factual
answer can have all gold atoms labeled `supported` yet be ineligible for
grounding when its citations are absent or invalid. The evaluator now records
`gold_semantically_supported` from atom labels and independently derives
`gold_grounding_eligible` from extracted claim provenance. False-grounding
metrics use only the latter.

Production remains stricter: it requires complete verification, valid exact
spans, and every claim to be semantically verified. The audit did not relax
coverage, citation, quote, timeout, or single-call safeguards.

## Verification

Focused evaluator tests cover false-grounding and the semantic-support versus
provenance distinction. Existing Phase 6.4 artifacts remain historical records
with their original field names and values; they were not regenerated.

## Saved-Artifact Results

The enabled Phase 6.4 held-out artifact was scored without inference or label
changes. Semantic support: precision `1.0000`, recall `0.6923`, F1 `0.8182`;
confusion matrix TP/FP/FN/TN `9/0/4/11`. Grounding eligibility: precision
`1.0000`, recall `0.8750`, F1 `0.9333`; confusion matrix `7/0/1/12`.

The 80% grounding-recall target is met. This does not change the original
semantic-support result or remove its 69.23% recall limitation. Phase 7 may
begin, but human label review and repeated held-out evaluation remain Phase 8
requirements.

Full offline regression: `168 passed, 1 skipped, 7 warnings` in 73.83s.
