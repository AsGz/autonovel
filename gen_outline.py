#!/usr/bin/env python3
"""Generate outline.md from seed + world + characters + mystery + craft."""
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
from autonovel.prompts import (
    OUTLINE_SYSTEM_PROMPT,
    build_outline_map_prompt,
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
    add_manual_generation_args(parser)
    parser.add_argument(
        "--manual-stage",
        choices=["map", "chunk"],
        help="Manual outline stage for --print-prompt or --response-file.",
    )
    parser.add_argument(
        "--chunk-index",
        type=int,
        default=1,
        help="Chunk number to print/write when --manual-stage=chunk (default: 1).",
    )
    return parser.parse_args()


def extract_voice_part2(voice_text: str) -> str:
    """Prefer the novel-specific voice section but degrade gracefully if missing."""
    voice_lines = voice_text.split("\n")
    for index, line in enumerate(voice_lines):
        if "Part 2" in line:
            return "\n".join(voice_lines[index:])
    return voice_text


def build_ranges(total_chapters: int, chapters_per_pass: int) -> list[tuple[int, int]]:
    ranges = []
    current = 1
    while current <= total_chapters:
        chunk_end = min(current + chapters_per_pass - 1, total_chapters)
        ranges.append((current, chunk_end))
        current = chunk_end + 1
    return ranges


def chunk_path_for(chunk_dir, chunk_index: int, chunk_start: int, chunk_end: int):
    return chunk_dir / f"chunk_{chunk_index:02d}_ch{chunk_start:02d}-{chunk_end:02d}.md"


def require_manual_stage(args) -> None:
    if (args.print_prompt or args.response_file) and not args.manual_stage:
        print(
            "ERROR: gen_outline.py manual mode requires --manual-stage map|chunk.",
            file=sys.stderr,
        )
        sys.exit(1)


def main():
    args = parse_args()
    require_manual_stage(args)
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
        outline_map_path = chunk_dir / "outline_map.md"
        if outline_map_path.exists():
            outline_map_path.unlink()

    outline_map_path = chunk_dir / "outline_map.md"
    map_prompt = build_outline_map_prompt(
        seed=seed,
        mystery=mystery,
        world=world,
        characters=characters,
        total_chapters=args.total_chapters,
    )

    if args.manual_stage == "map":
        if args.print_prompt:
            print_manual_prompt(OUTLINE_SYSTEM_PROMPT, map_prompt)
            return
        if args.response_file:
            outline_map = read_manual_response(args.response_file)
            write_artifact(outline_map_path, outline_map)
            print(f"Updated {outline_map_path.relative_to(BASE_DIR)}")
            return

    if outline_map_path.exists() and not args.no_resume:
        print(f"Reusing outline rhythm map: {outline_map_path}", file=sys.stderr)
        outline_map = outline_map_path.read_text(encoding="utf-8").strip()
    else:
        print("Calling writer model (Outline rhythm map)...", file=sys.stderr)
        outline_map = CLIENT.complete(
            model=SETTINGS.writer_model,
            system=OUTLINE_SYSTEM_PROMPT,
            prompt=map_prompt,
            max_tokens=3000,
            temperature=0.4,
        ).strip()
        outline_map_path.write_text(outline_map + "\n", encoding="utf-8")

    ranges = build_ranges(args.total_chapters, args.chapters_per_pass)
    chunk_count = len(ranges)
    completed_chunks: list[str] = []

    if args.manual_stage == "chunk":
        if args.chunk_index < 1 or args.chunk_index > chunk_count:
            print(
                f"ERROR: chunk index must be between 1 and {chunk_count}.",
                file=sys.stderr,
            )
            sys.exit(1)

        for previous_index, (previous_start, previous_end) in enumerate(
            ranges[: args.chunk_index - 1],
            start=1,
        ):
            previous_path = chunk_path_for(
                chunk_dir, previous_index, previous_start, previous_end
            )
            if not previous_path.exists():
                print(
                    f"ERROR: previous outline chunk is required: {previous_path}",
                    file=sys.stderr,
                )
                sys.exit(1)
            completed_chunks.append(previous_path.read_text(encoding="utf-8").strip())

        chunk_start, chunk_end = ranges[args.chunk_index - 1]
        chunk_path = chunk_path_for(chunk_dir, args.chunk_index, chunk_start, chunk_end)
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
            chunk_index=args.chunk_index,
            chunk_count=chunk_count,
            outline_map=outline_map,
        )
        if args.print_prompt:
            print_manual_prompt(OUTLINE_SYSTEM_PROMPT, prompt)
            return
        if args.response_file:
            chunk_text = read_manual_response(args.response_file)
            write_artifact(chunk_path, chunk_text)
            print(f"Updated {chunk_path.relative_to(BASE_DIR)}")
            return

    for chunk_index, (chunk_start, chunk_end) in enumerate(ranges, start=1):
        chunk_path = chunk_path_for(chunk_dir, chunk_index, chunk_start, chunk_end)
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
            outline_map=outline_map,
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
