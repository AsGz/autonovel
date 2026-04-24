#!/usr/bin/env python3
"""Generate the novel-specific Part 2 section of project/voice.md."""

from __future__ import annotations

import argparse
import sys

from autonovel.config import get_settings
from autonovel.llm import AnthropicClient
from autonovel.manual_io import (
    add_manual_generation_args,
    print_manual_prompt,
    read_manual_response,
    write_artifact,
)
from autonovel.prompts import VOICE_SYSTEM_PROMPT, build_voice_prompt

SETTINGS = get_settings()
CLIENT = AnthropicClient()


def split_voice_part1(voice_text: str) -> str:
    marker = "## Part 2:"
    index = voice_text.find(marker)
    if index == -1:
        return voice_text.rstrip() + "\n\n"
    return voice_text[:index].rstrip() + "\n\n"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    add_manual_generation_args(parser)
    return parser.parse_args()


def write_voice(part1: str, part2: str) -> None:
    write_artifact(SETTINGS.voice_path, part1 + part2)


def main():
    args = parse_args()

    if not SETTINGS.seed_path.exists():
        print(f"ERROR: seed file not found: {SETTINGS.seed_path}", file=sys.stderr)
        sys.exit(1)
    if not SETTINGS.voice_path.exists():
        print(f"ERROR: voice template not found: {SETTINGS.voice_path}", file=sys.stderr)
        sys.exit(1)

    seed = SETTINGS.seed_path.read_text(encoding="utf-8")
    current_voice = SETTINGS.voice_path.read_text(encoding="utf-8")
    part1 = split_voice_part1(current_voice)
    prompt = build_voice_prompt(seed=seed)

    if args.print_prompt:
        print_manual_prompt(VOICE_SYSTEM_PROMPT, prompt)
        return

    if args.response_file:
        part2 = read_manual_response(args.response_file)
        write_voice(part1, part2)
        print(f"Updated {SETTINGS.voice_path.relative_to(SETTINGS.base_dir)}")
        return

    print("Calling writer model...", file=sys.stderr)
    part2 = CLIENT.complete(
        model=SETTINGS.writer_model,
        system=VOICE_SYSTEM_PROMPT,
        prompt=prompt,
        max_tokens=6000,
        temperature=0.6,
    ).strip()

    write_voice(part1, part2)
    print(f"Updated {SETTINGS.voice_path.relative_to(SETTINGS.base_dir)}")


if __name__ == "__main__":
    main()
