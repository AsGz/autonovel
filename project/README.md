# Project Workspace

This directory stores novel-specific working documents and state, such as:

- `seed.txt`
- `voice.md`
- `world.md`
- `characters.md`
- `canon.md`
- `outline.md`
- `arc_summary.md`
- `manuscript.md`
- `state.json`
- `results.tsv`

The codebase currently supports both this layout and the legacy root-level layout.
If a file exists here, the pipeline prefers it. Otherwise it falls back to the
legacy location in the repository root.
