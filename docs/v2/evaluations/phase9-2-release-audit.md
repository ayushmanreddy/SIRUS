# Phase 9.2 Release Audit

Audit scope: code execution, network/API boundaries, uploads, prompt injection,
frontend rendering, secrets/logging, dependencies, lifecycle, V1/V2 defaults and
repository release state. No live services were launched.

## Decision

**No-go** for a public/shared release or a V2-default release. A trusted-local V1
release is conditionally acceptable only after the complete reviewed worktree is
committed and the residual risks below are accepted.

## Findings

- **Critical:** none found.
- **High:** APIs have no authentication. Compose publishes them to loopback, but
  the image listens on all interfaces; do not deploy it directly to a network.
- **High:** `ENABLE_CODE_EXECUTION=true` exposes arbitrary host Python through a
  demo-only sandbox. It is false by default; it must remain disabled.
- **High:** the audited release is not reproducible from `HEAD` (`a9afa42`): the
  worktree has tracked edits and untracked implementation/evaluation artifacts.
- **High:** V2-default evidence is contradictory/incomplete. The Phase 8.9 static
  audit retains baseline pending work; earlier optimized-default language is
  superseded. Use V1 dense as the release default.
- **Medium:** multipart parsing precedes the configured upload byte limit, so a
  request can consume temporary storage before rejection.
- **Medium:** `ollama:latest`, ranged requirements and no hash lock reduce supply
  chain reproducibility.
- **Medium:** retrieved document text reaches the model prompt. Prompt instructions
  mitigate injection but are not a trust boundary.
- **Low:** no credential/private-key pattern was found in tracked files or Git
  history. Audit logging redacts sensitive metadata; frontend response rendering
  uses text nodes for API content.

## Fixed Blockers

- Removed Google Fonts fetches from alternate local interfaces; all served pages
  are self-contained and do not disclose browser activity to Google.
- Made `phase7` and `phase86` lifecycle profiles mutually exclusive before start,
  preventing their shared Qdrant port collision.

## Browser Smoke Checklist

1. Open `/`, `/sirus-ui.html`, and `/knowledge-desk.html`; verify no third-party
   requests and local fonts render.
2. Verify ready, degraded (503), and recovery status labels without an answer
   being shown as grounded.
3. Start `site/serve.py --backend v1 --port 8080`, then query V1. Start separate
   preview proxies with `--backend v2-baseline --port 8082` or
   `--backend v2-optimized --port 8081`; verify the active label marks V2 as
   experimental and retrieved evidence is separate from claim verification, with
   document/page/passage citations, partial claims and conflicts visible.
4. Upload allowed PDF/TXT/DOCX files and reject unsupported/oversized files.
5. Confirm user/document text renders literally, not as HTML.
