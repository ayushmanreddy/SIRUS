# Phase 8.6: Exact Baseline Preparation

The pre-optimization V2 baseline is recoverable from preserved source history:
it is the V2 hybrid path before Phase 8.3 relevance-aware diversification and
Phase 8.4 atomic-claim prompt guidance. The current implementation exposes those
exact prior branches as `RELEVANCE_AWARE_DIVERSIFICATION=false` and
`ATOMIC_CLAIM_GUIDANCE=false`; no approximate prompt or selection recreation is
used.

`scripts/phase7-evaluation.ps1` prepares three isolated loopback APIs:

| Port | Configuration | Database | Collection |
|---:|---|---|---|
| 8000 | V1 dense | `phase7-v1.db` | `evaluation_phase7_v1_dense` |
| 8001 | optimized V2 hybrid | `phase7-v2.db` | `evaluation_phase7_v2_hybrid` |
| 8002 | recovered V2 baseline | `phase8-v2-baseline.db` | `evaluation_phase8_v2_baseline` |

All use the same existing Ollama endpoints, `llama3.2:3b`, `nomic-embed-text`,
Qdrant runtime, chunk/context settings and evaluator corpus ingestion. The
lifecycle script records the fourth owned process atomically and reports its
health. Future profiling must run configurations sequentially, not concurrently.
