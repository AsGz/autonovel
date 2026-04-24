#!/usr/bin/env python3
"""Check generated outlines for basic continuity and chunk integrity."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from autonovel.config import get_settings

SETTINGS = get_settings()


CHAPTER_PATTERNS = [
    re.compile(r"^###\s*Ch(?:apter)?\s*(\d+)\b", re.IGNORECASE | re.MULTILINE),
    re.compile(r"^###\s*第\s*(\d+)\s*章", re.MULTILINE),
]


def extract_chapter_numbers(text: str) -> list[int]:
    numbers: list[int] = []
    for pattern in CHAPTER_PATTERNS:
        numbers.extend(int(match) for match in pattern.findall(text))
    return sorted(set(numbers))


def check_outline_text(text: str, expected_total: int | None = None) -> list[str]:
    issues: list[str] = []
    numbers = extract_chapter_numbers(text)
    if not numbers:
        issues.append("未找到任何章节标题。")
        return issues

    expected_start = 1
    expected_end = expected_total or max(numbers)
    expected = set(range(expected_start, expected_end + 1))
    actual = set(numbers)

    missing = sorted(expected - actual)
    extra = sorted(actual - expected)
    if missing:
        issues.append(f"缺少章节: {missing}")
    if extra:
        issues.append(f"出现超出范围章节: {extra}")

    if "Foreshadowing Ledger" not in text and "伏笔" not in text:
        issues.append("未发现 Foreshadowing Ledger / 伏笔账本。")
    return issues


def check_chunks(expected_total: int | None = None) -> list[str]:
    issues: list[str] = []
    chunk_files = sorted(SETTINGS.outline_chunks_dir.glob("chunk_*.md"))
    if not chunk_files:
        return ["未找到 outline chunk 文件。"]

    combined = "\n\n".join(path.read_text(encoding="utf-8") for path in chunk_files)
    issues.extend(check_outline_text(combined, expected_total=expected_total))

    seen_ranges = []
    for path in chunk_files:
        match = re.search(r"ch(\d+)-(\d+)", path.name)
        if not match:
            issues.append(f"chunk 文件名缺少章节范围: {path.name}")
            continue
        start, end = int(match.group(1)), int(match.group(2))
        if start > end:
            issues.append(f"chunk 范围非法: {path.name}")
        seen_ranges.append((start, end))
    seen_ranges.sort()
    for (_, prev_end), (next_start, _) in zip(seen_ranges, seen_ranges[1:]):
        if next_start != prev_end + 1:
            issues.append(f"chunk 范围不连续: {prev_end} 后接 {next_start}")
    return issues


def main():
    parser = argparse.ArgumentParser(description="Check generated outline continuity.")
    parser.add_argument("--file", type=Path, default=SETTINGS.outline_path, help="Outline file to check.")
    parser.add_argument("--chunks", action="store_true", help="Check outline chunk files instead of outline.md.")
    parser.add_argument("--expected-total", type=int, default=None, help="Expected total chapter count.")
    parser.add_argument("--json", action="store_true", help="Print JSON output.")
    args = parser.parse_args()

    if args.chunks:
        issues = check_chunks(expected_total=args.expected_total)
    else:
        if not args.file.exists():
            issues = [f"outline file not found: {args.file}"]
        else:
            issues = check_outline_text(args.file.read_text(encoding="utf-8"), args.expected_total)

    if args.json:
        print(json.dumps({"ok": not issues, "issues": issues}, ensure_ascii=False, indent=2))
    else:
        if issues:
            print("OUTLINE CHECK: WARN")
            for issue in issues:
                print(f"- {issue}")
        else:
            print("OUTLINE CHECK: OK")

    sys.exit(0 if not issues else 1)


if __name__ == "__main__":
    main()
