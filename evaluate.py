#!/usr/bin/env python3
"""
evaluate.py -- Novel evaluation harness.

Usage:
  python evaluate.py --phase=foundation    # Score planning docs only
  python evaluate.py --chapter=5           # Score a single chapter
  python evaluate.py --full                # Score the entire novel
"""

from __future__ import annotations

import argparse

from autonovel.evaluation import (
    evaluate_chapter,
    evaluate_foundation,
    evaluate_full,
    load_all_chapters,
    load_chapter,
    load_file,
    load_layer_files,
    slop_score,
)
from autonovel.evaluation.reporting import print_result, save_eval_log


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Evaluate the novel")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--phase", choices=["foundation"], help="Evaluate planning documents")
    group.add_argument("--chapter", type=int, help="Evaluate a specific chapter number")
    group.add_argument("--full", action="store_true", help="Evaluate the entire novel")
    return parser


def main():
    args = build_parser().parse_args()

    if args.phase == "foundation":
        result = evaluate_foundation()
        score_key = "overall_score"
        mode = args.phase
    elif args.chapter is not None:
        result = evaluate_chapter(args.chapter)
        score_key = "overall_score"
        mode = f"ch{args.chapter:02d}"
    else:
        result = evaluate_full()
        score_key = "novel_score"
        mode = "full"

    print_result(result, score_key)
    log_path = save_eval_log(result, mode)
    print(f"\neval_log: {log_path}")


if __name__ == "__main__":
    main()
