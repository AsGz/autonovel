#!/usr/bin/env python3
"""Extract memory from a drafted chapter and update the memory bank."""
import json
import sys
from pathlib import Path

from autonovel.config import get_settings
from autonovel.json_utils import parse_json_response
from autonovel.llm import AnthropicClient
from autonovel.memory import (
    append_jsonl,
    default_char_states,
    default_chapter_summary,
    default_discovered_lore,
    default_story_summary,
    load_char_states,
    load_jsonl,
    load_discovered_lore,
    load_story_summary,
    normalize_event_log_entry,
    render_global_summary_markdown,
    render_recent_summary_markdown,
    render_discovered_lore_markdown,
    render_story_summary_markdown,
    save_json,
)
from autonovel.prompts import UPDATE_MEMORY_SYSTEM_PROMPT, build_update_memory_prompt
from autonovel.schema import SchemaValidationError, validate_memory_payload

SETTINGS = get_settings()
BASE_DIR = SETTINGS.base_dir
MEMORY_DIR = SETTINGS.memory_dir
CHAPTERS_DIR = SETTINGS.chapters_dir
CLIENT = AnthropicClient()

def load_file(path, default=""):
    try:
        return Path(path).read_text(encoding='utf-8')
    except FileNotFoundError:
        return default

def main():
    if len(sys.argv) < 2:
        print("Usage: python update_memory.py <chapter_number>")
        sys.exit(1)
        
    chapter_num = int(sys.argv[1])
    chapter_file = CHAPTERS_DIR / f"ch_{chapter_num:02d}.md"
    
    if not chapter_file.exists():
        print(f"Error: Chapter file {chapter_file} not found.")
        sys.exit(1)
        
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    
    char_states_file = MEMORY_DIR / "char_states.json"
    story_summary_json_file = MEMORY_DIR / "story_summary.json"
    story_summary_file = MEMORY_DIR / "story_summary.md"
    discovered_lore_json_file = MEMORY_DIR / "discovered_lore.json"
    discovered_lore_file = MEMORY_DIR / "discovered_lore.md"
    recent_summary_file = MEMORY_DIR / "recent_summary.md"
    global_summary_file = MEMORY_DIR / "global_summary.md"
    chapter_summaries_file = MEMORY_DIR / "chapter_summaries.jsonl"
    events_file = MEMORY_DIR / "events.jsonl"
    
    char_states = load_char_states(char_states_file)
    story_summary = load_story_summary(story_summary_json_file, story_summary_file)
    discovered_lore = load_discovered_lore(discovered_lore_json_file, discovered_lore_file)
    chapter_text = load_file(chapter_file)
    characters_def = load_file(SETTINGS.characters_path)
    
    prompt = build_update_memory_prompt(
        chapter_num=chapter_num,
        chapter_text=chapter_text,
        characters_def=characters_def,
        char_states=json.dumps(char_states, ensure_ascii=False, indent=2),
        story_summary=json.dumps(story_summary, ensure_ascii=False, indent=2),
        discovered_lore=json.dumps(discovered_lore, ensure_ascii=False, indent=2),
    )

    print(f"Updating memory for Chapter {chapter_num}...", file=sys.stderr)
    result = CLIENT.complete(
        model=SETTINGS.writer_model,
        system=UPDATE_MEMORY_SYSTEM_PROMPT,
        prompt=prompt,
        max_tokens=6000,
        temperature=0.3,
    )
    
    try:
        payload = parse_json_response(result)
    except ValueError as exc:
        print(f"Warning: failed to parse structured memory JSON: {exc}", file=sys.stderr)
        sys.exit(1)

    try:
        validated = validate_memory_payload(payload)
    except SchemaValidationError as exc:
        print(f"Warning: memory payload failed schema validation: {exc}", file=sys.stderr)
        sys.exit(1)

    next_char_states = validated.get("char_states", default_char_states())
    next_story_summary = validated.get("story_summary", default_story_summary())
    next_discovered_lore = validated.get("discovered_lore", default_discovered_lore())
    next_chapter_summary = validated.get("chapter_summary", default_chapter_summary(chapter_num))
    next_events = validated.get("events", [])

    save_json(char_states_file, next_char_states)
    save_json(story_summary_json_file, next_story_summary)
    save_json(discovered_lore_json_file, next_discovered_lore)

    story_summary_file.write_text(render_story_summary_markdown(next_story_summary), encoding="utf-8")
    global_summary_file.write_text(render_global_summary_markdown(next_story_summary), encoding="utf-8")
    discovered_lore_file.write_text(render_discovered_lore_markdown(next_discovered_lore), encoding="utf-8")

    chapter_summary_record = {
        "chapter": int(next_chapter_summary.get("chapter", chapter_num) or chapter_num),
        "title": str(next_chapter_summary.get("title", "")).strip(),
        "summary_points": [
            str(item).strip()
            for item in next_chapter_summary.get("summary_points", [])
            if str(item).strip()
        ],
    }
    append_jsonl(chapter_summaries_file, chapter_summary_record)

    normalized_events = []
    for item in next_events:
        normalized = normalize_event_log_entry(item, chapter_num)
        if normalized is not None:
            normalized_events.append(normalized)
            append_jsonl(events_file, normalized)

    all_chapter_summaries = load_jsonl(chapter_summaries_file)
    recent_summary_file.write_text(
        render_recent_summary_markdown(all_chapter_summaries),
        encoding="utf-8",
    )

    print(
        f"Successfully updated structured memory files ({len(normalized_events)} events)",
        file=sys.stderr,
    )

if __name__ == "__main__":
    main()
