# Phase 8.9 Static Audit

Existing Phase 8.6 manifests validated corpus/configuration before query execution
without reseeding. The fixed-evidence six-case development comparison completed
with `llama3.2:3b`: baseline grounded 4/6; revised grounded 3/6. Atomic claim
counts were unchanged (the atomic-citation case remained one compound unit).
Both modes rejected the semantic-paraphrase case with `coverage_incomplete`.
Revised additionally rejected compound-partial as `semantic_unsupported`; missing
information correctly failed provenance precheck in both modes. No improvement is
supported; retain baseline V2 as the Phase 8.4 default pending development work.

The V1 query-only diagnostic received HTTP 503 from `/documents/query` after the
fixed-evidence run, although `/health/ready` and `/system/status` remained ready.
No retry, other configuration run, artifact overwrite, reseed, lifecycle action
or inference followed. Therefore selection precision, independently labeled false
grounding, three-way diagnostic correctness and latency are unavailable for 8.9.

Release blockers: query-path availability mismatch, no atomic-claim improvement,
and incomplete three-way diagnostics. Existing 8.6 artifacts remain the only
three-way benchmark evidence.
