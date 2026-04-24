"""Top-level pipeline orchestration."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime

from autonovel.memory import initialize_memory_dir
from autonovel.preflight import print_preflight, run_preflight
from autonovel.run_manifest import finish_manifest, start_manifest

from .common import (
    SETTINGS,
    banner,
    clean_generated_outputs,
    count_words_in_chapters,
    ensure_workspace_directories,
    load_state,
    resolve_max_cycles,
    save_state,
    default_state,
)
from .constants import MAX_REVISION_CYCLES, PHASE_ORDER
from .drafting import run_drafting
from .export import run_export
from .foundation import run_foundation
from .revision import run_revision


def run_pipeline(args):
    """Run the full pipeline or a specific phase."""
    ensure_workspace_directories()
    if args.check:
        checks = run_preflight(phase=args.phase, strict=args.strict_check)
        ok = print_preflight(checks)
        if not ok:
            sys.exit(1)
        return

    if args.dry_run:
        checks = run_preflight(phase=args.phase, strict=False)
        ok = print_preflight(checks)
        if not ok:
            sys.exit(1)
        print("\nDRY RUN: 未执行任何生成、评估或文件清理。")
        return

    if (args.start_chapter is not None or args.end_chapter is not None) and args.phase != "drafting":
        print("ERROR: --start-chapter/--end-chapter 目前只支持 --phase drafting")
        sys.exit(2)

    if args.from_scratch:
        banner("STARTING FROM SCRATCH")
        if not SETTINGS.seed_path.exists():
            print("ERROR: seed.txt not found. Cannot start from scratch without a seed.")
            sys.exit(1)
        if not args.keep_outputs:
            clean_generated_outputs()
        initialize_memory_dir(SETTINGS.memory_dir)
        state = default_state()
        save_state(state)
    else:
        state = load_state()

    max_cycles = resolve_max_cycles(args.max_cycles)

    if args.phase:
        phases = [args.phase]
    else:
        current = state.get("phase", "foundation")
        if current == "complete":
            print("Pipeline already complete. Use --from-scratch to restart or --phase to run a specific phase.")
            return
        try:
            start_idx = PHASE_ORDER.index(current)
        except ValueError:
            start_idx = 0
        phases = PHASE_ORDER[start_idx:]

    banner(f"AUTONOVEL PIPELINE — phases: {', '.join(phases)}")
    print(
        f"  State: phase={state.get('phase')}, "
        f"foundation_score={state.get('foundation_score', 0)}, "
        f"chapters={state.get('chapters_drafted', 0)}/{state.get('chapters_total', '?')}, "
        f"novel_score={state.get('novel_score', 0)}"
    )

    start_time = datetime.now()
    manifest, manifest_path = start_manifest(args, phases, state)
    for phase in phases:
        try:
            if phase == "foundation":
                state = run_foundation(
                    state,
                    start_step=args.foundation_start_step,
                    single_pass=args.foundation_start_step != 1,
                )
            elif phase == "drafting":
                state = run_drafting(state, start_chapter=args.start_chapter, end_chapter=args.end_chapter)
            elif phase == "revision":
                state = run_revision(state, max_cycles=max_cycles)
            elif phase == "export":
                state = run_export(state)
            else:
                print(f"Unknown phase: {phase}")
                sys.exit(1)
        except KeyboardInterrupt:
            banner("INTERRUPTED — state saved")
            save_state(state)
            finish_manifest(manifest_path, manifest, state, status="interrupted")
            sys.exit(130)
        except Exception as exc:
            print(f"\n  FATAL ERROR in {phase}: {exc}")
            save_state(state)
            finish_manifest(manifest_path, manifest, state, status="failed", error=str(exc))
            raise

    elapsed = datetime.now() - start_time
    hours = elapsed.total_seconds() / 3600

    banner("PIPELINE COMPLETE")
    print(f"  Time:       {hours:.1f} hours")
    print(f"  Phase:      {state.get('phase')}")
    print(f"  Foundation: {state.get('foundation_score', 0)}")
    print(f"  Chapters:   {state.get('chapters_drafted', 0)}/{state.get('chapters_total', '?')}")
    print(f"  Words:      {count_words_in_chapters()}")
    print(f"  Novel:      {state.get('novel_score', 0)}")
    print(f"  Cycles:     {state.get('revision_cycle', 0)}")
    finish_manifest(manifest_path, manifest, state)
    print(f"  Manifest:   {manifest_path}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Autonovel pipeline orchestrator — seed to finished novel",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
Examples:
  python run_pipeline.py                     # resume from current state
  python run_pipeline.py --from-scratch      # start fresh from seed.txt
  python run_pipeline.py --from-scratch --keep-outputs
  python run_pipeline.py --phase foundation  # run only foundation
  python run_pipeline.py --phase drafting    # run only drafting
  python run_pipeline.py --phase revision    # run only revision
  python run_pipeline.py --phase export      # run only export
  python run_pipeline.py --max-cycles 4      # limit revision to 4 cycles
  python run_pipeline.py --check             # validate local prerequisites
  python run_pipeline.py --from-scratch --foundation-start-step 1
  python run_pipeline.py --phase drafting --start-chapter 8 --end-chapter 12
""",
    )

    parser.add_argument("--from-scratch", action="store_true", help="Reset state and start from seed.txt")
    parser.add_argument("--check", action="store_true", help="Run local preflight checks without calling LLMs")
    parser.add_argument("--strict-check", action="store_true", help="Treat empty structured files as preflight failures")
    parser.add_argument("--dry-run", action="store_true", help="Print preflight checks before running the selected phases")
    parser.add_argument(
        "--keep-outputs",
        action="store_true",
        help="With --from-scratch, keep existing generated outputs instead of cleaning outputs/.",
    )
    parser.add_argument("--phase", choices=PHASE_ORDER, help="Run only a specific phase")
    parser.add_argument(
        "--foundation-start-step",
        type=int,
        choices=sorted([1, 2, 3, 4, 5, 6]),
        default=1,
        help="Resume foundation from step: 1=voice, 2=world, 3=characters, 4=outline, 5=canon, 6=evaluate. Runs one pass when >1.",
    )
    parser.add_argument("--start-chapter", type=int, default=None, help="Draft/retry from this chapter number")
    parser.add_argument("--end-chapter", type=int, default=None, help="Draft/retry through this chapter number")
    parser.add_argument(
        "--max-cycles",
        type=int,
        default=None,
        help=f"Maximum revision cycles (default: {MAX_REVISION_CYCLES})",
    )
    return parser


def main():
    args = build_parser().parse_args()
    run_pipeline(args)
