# Outputs Workspace

This directory stores generated artifacts and intermediate outputs:

- `drafts/chapters/`
- `drafts/briefs/`
- `reports/edit_logs/`
- `reports/eval_logs/`
- `reports/memory/`
- `reports/arc_summary.md`
- `final/manuscript.md`

The codebase currently supports both this layout and the legacy root-level layout.
If a directory or file exists here, the pipeline prefers it. Otherwise it falls back
to the legacy location in the repository root.
