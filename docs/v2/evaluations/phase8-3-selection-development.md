# Phase 8.3: Selection Development

Separate development cases in `evaluation/selection/development/cases.json`
compare the previous document-diversification order with deterministic lexical
relevance-aware selection. No frozen benchmark or inference was used.

| Metric | Current | Relevance-aware |
|---|---:|---:|
| Selection precision | 0.667 | 0.917 |
| Required-source recall | 0.875 | 1.000 |
| Mean estimated context tokens | 39.5 | 35.0 |

The new rule does not force a non-overlapping second document and rejects it
after relevant evidence exists. It retains the two retention-policy conflict
sources because both overlap the comparison question, and overlap removal still
preserves citation IDs/provenance. Lexical relevance can miss paraphrases, so
future changes require new development cases and held-out evaluation; no tuning
was performed against frozen labels.
