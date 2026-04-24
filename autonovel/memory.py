"""Helpers for structured story memory."""

from __future__ import annotations

import json
import shutil
from pathlib import Path


MEMORY_SCHEMA_VERSION = 2


def _load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def _extract_markdown_bullets(path: Path) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    items = []
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("- "):
            items.append(line[2:].strip())
    return items


def default_char_states() -> dict:
    return {
        "schema_version": MEMORY_SCHEMA_VERSION,
        "chapter": 0,
        "characters": [],
    }


def default_story_summary() -> dict:
    return {
        "schema_version": MEMORY_SCHEMA_VERSION,
        "chapter": 0,
        "recent_summary": [],
        "global_summary": [],
    }


def default_discovered_lore() -> dict:
    return {
        "schema_version": MEMORY_SCHEMA_VERSION,
        "chapter": 0,
        "entries": [],
    }


def default_chapter_summary(chapter: int = 0) -> dict:
    return {
        "chapter": chapter,
        "title": "",
        "summary_points": [],
    }


def normalize_event_log_entry(item: dict, chapter: int) -> dict | None:
    if not isinstance(item, dict):
        return None
    actor = str(item.get("actor", "")).strip()
    event_type = str(item.get("event_type", "")).strip()
    summary = str(item.get("summary", "")).strip()
    if not summary:
        return None
    return {
        "chapter": int(item.get("chapter", chapter) or chapter),
        "actor": actor or "未指定",
        "event_type": event_type or "story_change",
        "summary": summary,
        "impact": str(item.get("impact", "medium")).strip() or "medium",
    }


def load_char_states(path: Path) -> dict:
    data = _load_json(path, default_char_states())
    data.setdefault("schema_version", MEMORY_SCHEMA_VERSION)
    data.setdefault("chapter", 0)
    data.setdefault("characters", [])
    normalized = []
    for item in data["characters"]:
        if not isinstance(item, dict):
            continue
        normalized.append(
            {
                "name": str(item.get("name", "")).strip(),
                "last_seen_chapter": int(item.get("last_seen_chapter", data["chapter"] or 0) or 0),
                "current_location": str(
                    item.get("current_location", item.get("location", "未知"))
                ).strip()
                or "未知",
                "emotional_state": str(item.get("emotional_state", "未知")).strip() or "未知",
                "physical_state": str(item.get("physical_state", "未知")).strip() or "未知",
                "active_goal": str(item.get("active_goal", "未知")).strip() or "未知",
                "key_relationships": item.get("key_relationships", {}) if isinstance(item.get("key_relationships", {}), dict) else {},
                "open_threads": item.get("open_threads", []) if isinstance(item.get("open_threads", []), list) else [],
            }
        )
    data["characters"] = normalized
    return data


def load_story_summary(path: Path, markdown_fallback: Path | None = None) -> dict:
    data = _load_json(path, default_story_summary())
    data.setdefault("schema_version", MEMORY_SCHEMA_VERSION)
    data.setdefault("chapter", 0)
    data["recent_summary"] = [str(x).strip() for x in data.get("recent_summary", []) if str(x).strip()]
    data["global_summary"] = [str(x).strip() for x in data.get("global_summary", []) if str(x).strip()]
    if not data["recent_summary"] and not data["global_summary"] and markdown_fallback is not None:
        fallback_items = _extract_markdown_bullets(markdown_fallback)
        data["global_summary"] = fallback_items
    return data


def load_discovered_lore(path: Path, markdown_fallback: Path | None = None) -> dict:
    data = _load_json(path, default_discovered_lore())
    data.setdefault("schema_version", MEMORY_SCHEMA_VERSION)
    data.setdefault("chapter", 0)
    normalized = []
    for item in data.get("entries", []):
        if not isinstance(item, dict):
            continue
        topic = str(item.get("topic", "")).strip()
        fact = str(item.get("fact", "")).strip()
        if not topic or not fact:
            continue
        normalized.append(
            {
                "topic": topic,
                "fact": fact,
                "first_revealed_chapter": int(item.get("first_revealed_chapter", data["chapter"] or 0) or 0),
                "status": str(item.get("status", "revealed")).strip() or "revealed",
            }
        )
    if not normalized and markdown_fallback is not None:
        for item in _extract_markdown_bullets(markdown_fallback):
            if ":" in item:
                topic, fact = item.split(":", 1)
            else:
                topic, fact = "未分类", item
            normalized.append(
                {
                    "topic": topic.replace("**", "").strip(),
                    "fact": fact.strip(),
                    "first_revealed_chapter": 0,
                    "status": "revealed",
                }
            )
    data["entries"] = normalized
    return data


def save_json(path: Path, payload: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def append_jsonl(path: Path, item: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(item, ensure_ascii=False) + "\n")


def initialize_memory_dir(memory_dir: Path):
    """Reset structured memory artifacts to a clean initial state."""
    if memory_dir.exists():
        shutil.rmtree(memory_dir)
    memory_dir.mkdir(parents=True, exist_ok=True)

    save_json(memory_dir / "char_states.json", default_char_states())
    save_json(memory_dir / "story_summary.json", default_story_summary())
    save_json(memory_dir / "discovered_lore.json", default_discovered_lore())

    (memory_dir / "story_summary.md").write_text(render_story_summary_markdown(default_story_summary()), encoding="utf-8")
    (memory_dir / "global_summary.md").write_text(render_global_summary_markdown(default_story_summary()), encoding="utf-8")
    (memory_dir / "recent_summary.md").write_text(render_recent_summary_markdown([]), encoding="utf-8")
    (memory_dir / "discovered_lore.md").write_text(render_discovered_lore_markdown(default_discovered_lore()), encoding="utf-8")

    for filename in ["events.jsonl", "chapter_summaries.jsonl"]:
        (memory_dir / filename).write_text("", encoding="utf-8")


def load_jsonl(path: Path) -> list[dict]:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []
    items = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict):
            items.append(payload)
    return items


def render_char_states_for_prompt(data: dict) -> str:
    lines = []
    for char in data.get("characters", []):
        lines.append(f"- {char['name']}")
        lines.append(f"  最近出场章节: {char['last_seen_chapter']}")
        lines.append(f"  当前地点: {char['current_location']}")
        lines.append(f"  情绪状态: {char['emotional_state']}")
        lines.append(f"  身体状态: {char['physical_state']}")
        lines.append(f"  当前目标: {char['active_goal']}")
        rels = char.get("key_relationships", {})
        if rels:
            lines.append("  关键关系:")
            for name, desc in rels.items():
                lines.append(f"  - {name}: {desc}")
        threads = char.get("open_threads", [])
        if threads:
            lines.append("  未决线程:")
            for thread in threads:
                lines.append(f"  - {thread}")
    return "\n".join(lines) if lines else "(暂无角色动态记忆)"


def render_story_summary_for_prompt(data: dict) -> str:
    parts = []
    recent = data.get("recent_summary", [])
    global_summary = data.get("global_summary", [])
    if recent:
        parts.append("最近章节摘要：")
        parts.extend(f"- {item}" for item in recent)
    if global_summary:
        parts.append("")
        parts.append("全局故事摘要：")
        parts.extend(f"- {item}" for item in global_summary)
    return "\n".join(parts).strip() if parts else "(暂无故事摘要)"


def render_discovered_lore_for_prompt(data: dict) -> str:
    lines = []
    for entry in data.get("entries", []):
        lines.append(
            f"- [{entry['topic']}] {entry['fact']} "
            f"(首次揭示: Ch {entry['first_revealed_chapter']}, 状态: {entry['status']})"
        )
    return "\n".join(lines) if lines else "(暂无已揭示设定)"


def render_story_summary_markdown(data: dict) -> str:
    lines = ["## Story Summary", ""]
    if data.get("recent_summary"):
        lines.append("### Recent Summary")
        lines.extend(f"- {item}" for item in data["recent_summary"])
        lines.append("")
    if data.get("global_summary"):
        lines.append("### Global Summary")
        lines.extend(f"- {item}" for item in data["global_summary"])
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def render_global_summary_markdown(data: dict) -> str:
    lines = ["## Global Story Summary", ""]
    for item in data.get("global_summary", []):
        lines.append(f"- {item}")
    if len(lines) == 2:
        lines.append("- 暂无条目")
    return "\n".join(lines).strip() + "\n"


def render_discovered_lore_markdown(data: dict) -> str:
    lines = ["## Discovered Lore", ""]
    for entry in data.get("entries", []):
        lines.append(
            f"- **{entry['topic']}**: {entry['fact']} "
            f"(首次揭示于 Ch {entry['first_revealed_chapter']}; 状态: {entry['status']})"
        )
    if len(lines) == 2:
        lines.append("- 暂无条目")
    return "\n".join(lines).strip() + "\n"


def render_recent_summary_markdown(chapter_summaries: list[dict], recent_count: int = 5) -> str:
    lines = ["## Recent Chapter Summaries", ""]
    for item in chapter_summaries[-recent_count:]:
        chapter = item.get("chapter", "?")
        title = item.get("title", "").strip()
        header = f"### Ch {chapter}"
        if title:
            header += f": {title}"
        lines.append(header)
        for point in item.get("summary_points", []):
            lines.append(f"- {point}")
        lines.append("")
    if len(lines) == 2:
        lines.append("- 暂无条目")
    return "\n".join(lines).strip() + "\n"
