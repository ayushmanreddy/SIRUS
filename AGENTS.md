# SIRUS Working Instructions

- Minimize token consumption.
- Read `docs/v2/PROGRESS.md` at session start.
- Inspect only files relevant to the current task; never repeat completed repository audits.
- Exclude `.venv`, model binaries, caches, generated files, and unrelated directories.
- Use targeted searches instead of broad recursive reads.
- Make minimal, focused code changes; do not rewrite working modules unnecessarily.
- Do not print complete source files or large diffs.
- Run targeted tests first and the full suite at milestone completion; report failures concisely.
- Update `docs/v2/PROGRESS.md` after each milestone.
- Keep final responses under 250 words unless a blocker requires explanation.
- Never sacrifice correctness or security to save tokens.
- Preserve V1 data, models, collection, and untracked `work/` directory.
- Do not install dependencies, download models, perform destructive operations, or push remotely without approval.

## Isolated Evaluation Services

- Do not launch or stop evaluation services ad hoc with `Start-Process`.
- Use `scripts/phase7-evaluation.ps1 start|status|stop` only when explicitly approved.
- The script records PID and process start time before stopping only its own process trees.
- It binds Qdrant and APIs to loopback and uses `E:\SIRUS-TEMP` databases and
  `evaluation_phase7_*` collections. It never targets V1 collections or user data.
- Verify `status` health endpoints before any benchmark; retain logs in
  `E:\SIRUS-TEMP`; stop tracked processes after the evaluation.
