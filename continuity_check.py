#!/usr/bin/env python3
"""Run lightweight continuity checks against structured story memory."""

from __future__ import annotations

import argparse
import json
import sys

from autonovel.config import get_settings
from autonovel.memory import (
    load_char_states,
    load_discovered_lore,
    load_jsonl,
    load_story_summary,
)

SETTINGS = get_settings()


def check_char_states(payload: dict, issues: list[str]):
    seen_names = set()
    for item in payload.get("characters", []):
        name = item.get("name", "").strip()
        if not name:
            issues.append("角色状态中存在空角色名。")
            continue
        if name in seen_names:
            issues.append(f"角色状态出现重复角色：{name}")
        seen_names.add(name)
        if item.get("last_seen_chapter", 0) < 0:
            issues.append(f"{name} 的 last_seen_chapter 非法。")
        if not item.get("current_location", "").strip():
            issues.append(f"{name} 缺少 current_location。")
        if not item.get("emotional_state", "").strip():
            issues.append(f"{name} 缺少 emotional_state。")


def check_story_summary(payload: dict, issues: list[str]):
    recent = payload.get("recent_summary", [])
    global_summary = payload.get("global_summary", [])
    if len(recent) > 12:
        issues.append("recent_summary 过长，建议控制在 12 条以内。")
    if len(global_summary) > 16:
        issues.append("global_summary 过长，建议控制在 16 条以内。")


def check_discovered_lore(payload: dict, issues: list[str]):
    seen_pairs = set()
    for item in payload.get("entries", []):
        pair = (item.get("topic", "").strip(), item.get("fact", "").strip())
        if not pair[0] or not pair[1]:
            issues.append("discovered_lore 中存在空 topic 或 fact。")
            continue
        if pair in seen_pairs:
            issues.append(f"发现重复 lore 条目：{pair[0]}")
        seen_pairs.add(pair)


def check_event_log(events: list[dict], chapter_summaries: list[dict], issues: list[str]):
    if not events:
        issues.append("events.jsonl 为空。")
        return
    chapters_with_summary = {int(item.get("chapter", 0) or 0) for item in chapter_summaries}
    summary_counts: dict[int, int] = {}
    for item in chapter_summaries:
        chapter = int(item.get("chapter", 0) or 0)
        summary_counts[chapter] = summary_counts.get(chapter, 0) + 1
    for chapter, count in summary_counts.items():
        if count > 1:
            issues.append(f"Chapter {chapter} 的章节摘要重复记录了 {count} 次。")
    for event in events[-50:]:
        chapter = int(event.get("chapter", 0) or 0)
        if chapter <= 0:
            issues.append("事件日志中存在非法 chapter。")
        if not str(event.get("summary", "")).strip():
            issues.append(f"Chapter {chapter} 的事件缺少 summary。")
        if chapter not in chapters_with_summary:
            issues.append(f"Chapter {chapter} 有事件记录，但缺少章节摘要。")


def run_checks() -> list[str]:
    memory_dir = SETTINGS.memory_dir
    issues: list[str] = []
    check_char_states(load_char_states(memory_dir / "char_states.json"), issues)
    check_story_summary(load_story_summary(memory_dir / "story_summary.json", memory_dir / "story_summary.md"), issues)
    check_discovered_lore(load_discovered_lore(memory_dir / "discovered_lore.json", memory_dir / "discovered_lore.md"), issues)
    check_event_log(
        load_jsonl(memory_dir / "events.jsonl"),
        load_jsonl(memory_dir / "chapter_summaries.jsonl"),
        issues,
    )
    return issues


def main():
    parser = argparse.ArgumentParser(description="Run continuity checks on structured memory.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON output.")
    args = parser.parse_args()

    issues = run_checks()
    if args.json:
        print(json.dumps({"ok": not issues, "issues": issues}, ensure_ascii=False, indent=2))
    else:
        if issues:
            print("CONTINUITY CHECK: WARN")
            for issue in issues:
                print(f"- {issue}")
        else:
            print("CONTINUITY CHECK: OK")

    sys.exit(0 if not issues else 1)


if __name__ == "__main__":
    main()
