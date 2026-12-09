# Phase 9.3 Release Preparation

## Release Position

Release only **V1 dense** as the stable trusted-local default. V2 structured/hybrid
and verification features are experimental preview and must use isolated collection
and SQLite namespaces. Do not publish a shared/public deployment: there is no API
authentication and the demo code executor must remain disabled.

## Evidence, Including Contradictions

The frozen three-run Phase 8.6 comparison recorded required-source recall `.975`
for V1, V2 baseline, and V2 optimized. Correctness was `.583/.583/.567`; citation
coverage `.657/.689/.814`; abstention `.783/.900/1.000`; grounding
`.000/.050/.150`; p50/p95 latency ms `1745/3937`, `2669/7240`, `2842/8442`.
Optimized V2 improved citations, abstention and observed grounding, but did not
improve correctness and had the highest p95. Those runs lacked source eligibility,
selection precision, false-grounding and rejection diagnostics.

The later one-run resumed diagnostics retained `.975` recall and `.611111`
selection precision across all modes. They showed correctness `.45/.55/.55`, zero
observed false-grounding cases, and p50/p95 ms `2893/11125`, `11792/31708`,
`5291/15375`. These legacy manifests did not bind grounding-label hashes, so they
do not resolve the frozen-run telemetry gap. The six-case Phase 8.4 comparison
also found revised grounding `3/6` versus baseline `4/6`, with no atomic-claim
improvement. Do not cherry-pick the favorable V2 metrics.

## Hardware And Reproduction

Measured host: Ryzen 7 7435HS, 16 GiB RAM, RTX 3050 Laptop GPU (4 GiB VRAM),
Ollama `llama3.2:3b` and `nomic-embed-text`. The supported local setup is Python
3.11+, Ollama, Qdrant, and the dependencies in `requirements-dev.txt`.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pytest -q
Copy-Item .env.example .env
# Keep STRUCTURED_PROCESSING_ENABLED=false and RETRIEVAL_MODE=dense for V1.
```

Use the README native or Compose commands to start a manually managed local stack;
this preparation task did not launch one. Run the browser checklist in
`phase9-2-release-audit.md` only against an approved local release candidate.

## Draft Release Notes

- Stable V1: local PDF/TXT/DOCX ingestion, dense retrieval, source/page citations,
  readiness checks, and a self-contained local UI.
- Preview V2: structured/hybrid retrieval and claim-verification telemetry, with
  explicit experimental status and no default migration.
- Security: loopback is required; no authentication, no public deployment, and
  `ENABLE_CODE_EXECUTION=false`.
- Known limits: prompt injection is not a hard boundary; upload parsing may use
  temporary storage before the byte limit; dependencies are not hash-locked.

## Intended Release Files

Include reviewed application/configuration changes, `site/`, tests, evaluation
fixtures/runners, manifests and reports under `docs/v2/evaluations/`, plus README,
architecture, runbook and progress documentation. Exclude `.env`, virtual
environments, model binaries, caches, user data, `E:\SIRUS-TEMP` artifacts and
untracked `work/`. Review every current tracked/untracked worktree change before
staging; `HEAD` does not yet contain the evaluated work.
