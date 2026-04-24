#!/usr/bin/env python3
"""Generate canon.md by extracting all hard facts from world.md + characters.md."""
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
from autonovel.prompts import CANON_SYSTEM_PROMPT, build_canon_prompt

SETTINGS = get_settings()
BASE_DIR = SETTINGS.base_dir
CLIENT = AnthropicClient()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    add_manual_generation_args(parser)
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    world = SETTINGS.world_path.read_text(encoding="utf-8")
    characters = SETTINGS.characters_path.read_text(encoding="utf-8")
    seed = SETTINGS.seed_path.read_text(encoding="utf-8")
    prompt = build_canon_prompt(seed=seed, world=world, characters=characters)

    if args.print_prompt:
        print_manual_prompt(CANON_SYSTEM_PROMPT, prompt)
        return

    if args.response_file:
        result = read_manual_response(args.response_file)
        write_artifact(SETTINGS.canon_path, result)
        print(f"Updated {SETTINGS.canon_path.relative_to(BASE_DIR)}")
        return

    print("Calling writer model...", file=sys.stderr)
    result = CLIENT.complete(
        model=SETTINGS.writer_model,
        system=CANON_SYSTEM_PROMPT,
        prompt=prompt,
        max_tokens=8000,
        temperature=0.2,
    )
    print(result)


if __name__ == "__main__":
    main()
