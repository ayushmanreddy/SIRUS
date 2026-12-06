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
