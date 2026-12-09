# Phase 8.4: Generation And Verification Development

Separate development cases are frozen in
`evaluation/generation/development/cases.json`. V2-only generation guidance now
requires atomic sentences, immediate citations, no mixed-source compounds, and
careful duration/quantity paraphrases. The verifier explicitly recognizes
conventional duration equivalence while retaining exact-span, provenance,
coverage, fail-closed, and one-call requirements.

The manually managed services were offline during this implementation, so no
existing-model baseline/revised comparison ran. A future approved development
run must retain Phase 8.2 rejection categories; frozen benchmarks remain untouched.
