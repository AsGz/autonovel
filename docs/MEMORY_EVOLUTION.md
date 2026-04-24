# Memory Evolution Todo

This roadmap keeps the memory system practical and incrementally shippable.

- [x] Step 1: Introduce a lightweight structured memory schema.
  - Goal: keep the current memory idea, but make updates safer and easier to validate.
  - Deliverables:
    - structured `char_states.json`
    - structured `story_summary.json`
    - structured `discovered_lore.json`
    - human-readable Markdown mirrors for debugging
    - compatible prompt rendering for chapter drafting

- [x] Step 2: Add append-only event memory.
  - Goal: stop losing information when snapshots are overwritten.
  - Deliverables:
    - `events.jsonl`
    - one event record per important chapter change
    - replay/debug tooling

- [x] Step 3: Add layered summaries.
  - Goal: stop context from growing without bound.
  - Deliverables:
    - recent-summary view
    - full-arc compressed summary
    - chapter-by-chapter summary log

- [x] Step 4: Add continuity checks.
  - Goal: catch state drift before it reaches later chapters.
  - Deliverables:
    - character location / injury consistency checks
    - lore contradiction checks
    - unresolved thread / payoff checks

## Notes

- We are intentionally not jumping to a graph-heavy system yet.
- The focus is reliability, observability, and low debugging cost.
