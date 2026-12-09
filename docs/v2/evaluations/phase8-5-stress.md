# Phase 8.5: Offline Stress Coverage

Deterministic stress tests cover oversized and overflowed context, duplicate and
conflicting sources, lexical duration paraphrases, malformed verifier output and
timeouts. They require provenance-bearing selection decisions and fail closed.

`scripts/profile_selection_stress.py` profiles only in-process selection with
`perf_counter` and `tracemalloc`; it neither loads models nor contacts services.
One 500-candidate run selected 16, rejected 484, used 2707 estimated tokens,
took 232.255 ms and peaked at 170,368 traced Python bytes. This is an
environment-specific smoke measurement, not a latency benchmark.
Phase 8.6 live profiling should sample manually managed API/Qdrant/Ollama process
CPU, working set and GPU memory before warm-up, during paired queries and after
drain, with service health and tracked ownership recorded. No production or V1
resources may be targeted.
