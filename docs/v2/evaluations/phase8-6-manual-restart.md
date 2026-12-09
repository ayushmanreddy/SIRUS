# Phase 8.6 Manual Restart

New namespaces are unused: `evaluation_phase86_v1_dense`,
`evaluation_phase86_v2_baseline`, and `evaluation_phase86_v2_optimized` all
returned Qdrant HTTP 404 before this configuration was written. Existing Phase 7
collections, databases and artifacts must not be deleted or reused.

Run manually from `E:\SIRUS` after stopping the tracked previous stack:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\phase7-evaluation.ps1 stop
```

Start Qdrant with the existing loopback Phase 7 config, then start each API using
the matching entry in `configs/phase8-6-evaluation.json`; set all shared URLs and
models exactly as listed, plus that entry's database, collection, structured,
retrieval, relevance-aware and atomic-guidance values. Bind V1/baseline/optimized
APIs to `127.0.0.1:8000/8002/8001` respectively. Verify `/health/ready` and
`/system/status` for all three before invoking `evaluate_multidocument_repeated.py
seed` once per API, then `query --repetitions 3` sequentially.
