# Phase 9.4 Experimental Preview Checkpoint

## Status

V1 dense remains the stable trusted-local default. V2 baseline and optimized modes
remain experimental preview: do not promote either to default or use them for a
public/shared deployment.

## Browser Results

Observed in the V2 browser path:

- The structural introduction is no longer extracted as an uncited claim.
- The UI presents hybrid values as `retrieval score`, not a percent match.
- Five factual claims then received batch-wide `invalid_span`; this is expected
  fail-closed behavior after a model verdict supplied an out-of-claim citation or
  non-verbatim supporting quote. Diagnostics intentionally do not retain raw
  verifier quotes, so no mapping/truncation/normalization defect was confirmed.

Not run or not marked passed: complete V1 browser smoke, alternate-page checks,
third-party request inspection, upload rejection, literal-HTML rendering, and
ready/degraded/recovery UI transitions. Use the checklist in `phase9-2-release-audit.md`.

## Release Review

`git diff --check` passed. Reviewed release candidates are application/configuration
changes, `site/`, tests, evaluation fixtures/runners, manifests/reports, and
README/architecture/runbook/progress documentation. Exclude `.env`, `.venv`, model
binaries, caches, user data, `E:\SIRUS-TEMP`, and `work/`. No credential or private
key pattern was found in tracked or intended untracked release content.

Release readiness: conditional **trusted-local V1 only**, after individual review
and commit of the full worktree; V2 preview/public release remains no-go.
