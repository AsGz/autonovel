#!/usr/bin/env python3
"""Generate outline.md from seed + world + characters + mystery + craft."""
import argparse
import sys

from autonovel.config import get_settings
from autonovel.llm import AnthropicClient
from autonovel.prompts import (
    OUTLINE_SYSTEM_PROMPT,
    build_outline_chunk_prompt,
)
from outline_check import check_outline_text

SETTINGS = get_settings()
BASE_DIR = SETTINGS.base_dir
DOCS_DIR = SETTINGS.docs_dir
CLIENT = AnthropicClient()


def parse_args():
    parser = argparse.ArgumentParser(
        description="Generate a chapter outline in multiple LLM passes.",
        epilog=(
            "Examples:\n"
            "  python gen_outline.py\n"
            "  python gen_outline.py --total-chapters 32\n"
            "  python gen_outline.py --total-chapters 40 --chapters-per-pass 8\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--total-chapters",
        type=int,
        default=24,
        help="Target total chapter count for the outline (default: 24)",
    )
    parser.add_argument(
        "--chapters-per-pass",
        type=int,
        default=12,
        help="How many chapters to generate in each LLM pass (default: 12)",
    )
    parser.add_argument(
        "--no-resume",
        action="store_true",
        help="Ignore existing outline chunk files and regenerate every pass.",
    )
    parser.add_argument(
        "--clear-chunks",
        action="store_true",
        help="Delete existing outline chunk files before generating.",
    )
    return parser.parse_args()


def extract_voice_part2(voice_text: str) -> str:
    """Prefer the novel-specific voice section but degrade gracefully if missing."""
    voice_lines = voice_text.split("\n")
    for index, line in enumerate(voice_lines):
        if "Part 2" in line:
            return "\n".join(voice_lines[index:])
    return voice_text


def main():
    args = parse_args()
    if args.total_chapters < 4:
        print("ERROR: total chapters must be at least 4.", file=sys.stderr)
        sys.exit(1)
    if args.chapters_per_pass < 2:
        print("ERROR: chapters per pass must be at least 2.", file=sys.stderr)
        sys.exit(1)

    seed = SETTINGS.seed_path.read_text()
    world = SETTINGS.world_path.read_text()
    characters = SETTINGS.characters_path.read_text()
    mystery = (BASE_DIR / "MYSTERY.md").read_text()
    craft = (DOCS_DIR / "CRAFT.md").read_text()
    voice_part2 = extract_voice_part2(SETTINGS.voice_path.read_text())
    chunk_dir = SETTINGS.outline_chunks_dir
    chunk_dir.mkdir(parents=True, exist_ok=True)
    if args.clear_chunks:
        for path in chunk_dir.glob("chunk_*.md"):
            path.unlink()

    ranges = []
    current = 1
    while current <= args.total_chapters:
        chunk_end = min(current + args.chapters_per_pass - 1, args.total_chapters)
        ranges.append((current, chunk_end))
        current = chunk_end + 1

    chunk_count = len(ranges)
    completed_chunks: list[str] = []

    for chunk_index, (chunk_start, chunk_end) in enumerate(ranges, start=1):
        chunk_path = chunk_dir / f"chunk_{chunk_index:02d}_ch{chunk_start:02d}-{chunk_end:02d}.md"
        if chunk_path.exists() and not args.no_resume:
            print(
                f"Reusing outline chunk {chunk_index}/{chunk_count}: {chunk_path}",
                file=sys.stderr,
            )
            completed_chunks.append(chunk_path.read_text(encoding="utf-8").strip())
            continue

        prompt = build_outline_chunk_prompt(
            seed=seed,
            mystery=mystery,
            world=world,
            characters=characters,
            voice_part2=voice_part2,
            craft=craft,
            total_chapters=args.total_chapters,
            chunk_start=chunk_start,
            chunk_end=chunk_end,
            previous_chunks="\n\n".join(completed_chunks),
            chunk_index=chunk_index,
            chunk_count=chunk_count,
        )

        suffix = " + Ledger" if chunk_index == chunk_count else ""
        print(
            f"Calling writer model (Pass {chunk_index}/{chunk_count} - Chapters {chunk_start}-{chunk_end}{suffix})...",
            file=sys.stderr,
        )
        chunk_result = CLIENT.complete(
            model=SETTINGS.writer_model,
            system=OUTLINE_SYSTEM_PROMPT,
            prompt=prompt,
            max_tokens=6000,
            temperature=0.5,
        )
        chunk_text = chunk_result.strip()
        chunk_path.write_text(chunk_text + "\n", encoding="utf-8")
        completed_chunks.append(chunk_text)

    outline_text = "\n\n".join(completed_chunks)
    issues = check_outline_text(outline_text, expected_total=args.total_chapters)
    if issues:
        print("WARNING: outline continuity check reported issues:", file=sys.stderr)
        for issue in issues:
            print(f"  - {issue}", file=sys.stderr)

    print(outline_text)


if __name__ == "__main__":
    main()
