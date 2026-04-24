#!/usr/bin/env python3
"""
seed.py -- Generate fantasy novel seed concepts.

Usage:
  uv run python seed.py              # Generate 10 concepts, pick one
  uv run python seed.py --count=5    # Generate 5 concepts
  uv run python seed.py --theme "山海经都市奇幻" --count=3
  uv run python seed.py --riff "magic costs memories"  # Riff on an idea
"""

import argparse
import sys

from autonovel.config import get_settings
from autonovel.llm import AnthropicClient
from autonovel.prompts import SEED_SYSTEM_PROMPT, build_seed_prompt

SETTINGS = get_settings()
CLIENT = AnthropicClient()

def main():
    parser = argparse.ArgumentParser(description="Generate novel seed concepts")
    parser.add_argument("--count", type=int, default=10,
                        help="Number of concepts to generate (default: 10)")
    parser.add_argument("--theme", type=str, default=None,
                        help="Theme or direction to constrain generated concepts")
    parser.add_argument("--riff", type=str, default=None,
                        help="Riff on an existing idea")
    args = parser.parse_args()

    if args.count <= 0:
        print("ERROR: --count must be a positive integer")
        sys.exit(2)

    if not SETTINGS.anthropic_api_key:
        print("ERROR: Set ANTHROPIC_API_KEY in .env first")
        sys.exit(1)

    if args.riff:
        print(f"Riffing on: {args.riff}\n")
        if args.theme:
            print(f"Theme: {args.theme}\n")
        prompt = build_seed_prompt(count=args.count, idea=args.riff, theme=args.theme)
    else:
        print(f"Generating {args.count} seed concepts...\n")
        if args.theme:
            print(f"Theme: {args.theme}\n")
        prompt = build_seed_prompt(count=args.count, theme=args.theme)

    result = CLIENT.complete(
        model=SETTINGS.writer_model,
        system=SEED_SYSTEM_PROMPT,
        prompt=prompt,
        max_tokens=8000,
        temperature=1.0,
    )
    print(result)
    print("\n" + "=" * 60)
    print(f"To pick a seed, copy the concept you like into {SETTINGS.seed_path}:")
    print(f"  nano {SETTINGS.seed_path.relative_to(SETTINGS.base_dir)}")
    print("Or remix several concepts into your own seed.")
    print("Then proceed to Step 2 in docs/WORKFLOW.md.")


if __name__ == "__main__":
    main()
