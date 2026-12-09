# Phase 8.8: Repeated Evaluator Telemetry

Future seed manifests bind `grounding_labels.json` by SHA-256. Query-only rows
retain required and selected source IDs, metadata-only candidate/selection
decisions, claim verdicts including rejection categories, and stage timings.

Selection precision excludes queries without required sources from its denominator.
False grounding uses separate pre-authored `gold_grounding_eligible` labels and
reports both false-grounded cases / all cases and false-grounded / grounded cases.
Labels are assistant-authored and not human-reviewed.

The fixed-evidence Phase 8.4 development cases and baseline feature switches are
ready for a future manually managed run; this change performs no inference.
Existing Phase 8.6 artifacts intentionally remain unchanged and cannot gain these
fields retrospectively. Diagnostics contain IDs, scores, reasons and verdicts,
not evidence payload text.
