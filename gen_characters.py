#!/usr/bin/env python3
"""One-shot characters.md generator for foundation phase."""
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
from autonovel.prompts import CHARACTERS_SYSTEM_PROMPT, build_characters_prompt

SETTINGS = get_settings()
BASE_DIR = SETTINGS.base_dir
CLIENT = AnthropicClient()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    add_manual_generation_args(parser)
    return parser.parse_args()


def extract_voice_part2(voice: str) -> str:
    voice_lines = voice.split("\n")
    part2_start = next(i for i, line in enumerate(voice_lines) if "Part 2" in line)
    return "\n".join(voice_lines[part2_start:])


def main() -> None:
    args = parse_args()

    seed = SETTINGS.seed_path.read_text(encoding="utf-8")
    world = SETTINGS.world_path.read_text(encoding="utf-8")
    voice = SETTINGS.voice_path.read_text(encoding="utf-8")
    voice_part2 = extract_voice_part2(voice)
    prompt = build_characters_prompt(seed=seed, world=world, voice_part2=voice_part2)

    if args.print_prompt:
        print_manual_prompt(CHARACTERS_SYSTEM_PROMPT, prompt)
        return

    if args.response_file:
        result = read_manual_response(args.response_file)
        write_artifact(SETTINGS.characters_path, result)
        print(f"Updated {SETTINGS.characters_path.relative_to(BASE_DIR)}")
        return

    print("Calling writer model...", file=sys.stderr)
    result = CLIENT.complete(
        model=SETTINGS.writer_model,
        system=CHARACTERS_SYSTEM_PROMPT,
        prompt=prompt,
        max_tokens=8000,
        temperature=0.7,
    )
    print(result)


if __name__ == "__main__":
    main()
