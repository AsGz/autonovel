"""Helpers for manual prompt/response debugging flows."""

from __future__ import annotations

import argparse
from pathlib import Path


def add_manual_generation_args(parser: argparse.ArgumentParser) -> None:
    """Add common flags for scripts that can be driven manually."""
    parser.add_argument(
        "--print-prompt",
        action="store_true",
        help="Print the exact system/user prompt and exit without calling the LLM.",
    )
    parser.add_argument(
        "--response-file",
        type=Path,
        help="Read a manually obtained LLM response from this file and write the target artifact.",
    )


def format_prompt_for_manual_use(system: str, prompt: str) -> str:
    return f"=== SYSTEM PROMPT ===\n{system.strip()}\n\n=== USER PROMPT ===\n{prompt.strip()}\n"


def print_manual_prompt(system: str, prompt: str) -> None:
    print(format_prompt_for_manual_use(system, prompt))


def read_manual_response(path: Path) -> str:
    response = path.read_text(encoding="utf-8").strip()
    if not response:
        raise ValueError(f"Response file is empty: {path}")
    return response


def write_artifact(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")
