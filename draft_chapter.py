#!/usr/bin/env python3
"""Draft a single chapter using the writer model."""
import re
import sys
from pathlib import Path

from autonovel.config import get_settings
from autonovel.llm import AnthropicClient
from autonovel.memory import (
    load_char_states,
    load_discovered_lore,
    load_story_summary,
    render_char_states_for_prompt,
    render_discovered_lore_for_prompt,
    render_story_summary_for_prompt,
)
from autonovel.prompts import DRAFT_CHAPTER_SYSTEM_PROMPT, build_draft_chapter_prompt

SETTINGS = get_settings()
BASE_DIR = SETTINGS.base_dir
CHAPTERS_DIR = SETTINGS.chapters_dir
CLIENT = AnthropicClient()

def load_file(path):
    try:
        return Path(path).read_text()
    except FileNotFoundError:
        return ""

def extract_chapter_outline(outline_text, chapter_num):
    """Extract a specific chapter's outline entry."""
    # Matches both "### Ch 1:" and "### 第1章："
    pattern = rf'### (?:Ch|第)\s*{chapter_num}\s*(?::|章：).*?(?=### (?:Ch|第)\s*{chapter_num + 1}\s*(?::|章：)|## 伏笔账本|## Foreshadowing|$)'
    match = re.search(pattern, outline_text, re.DOTALL | re.IGNORECASE)
    return match.group(0).strip() if match else "(not found)"

def extract_next_chapter_outline(outline_text, chapter_num):
    """Extract the next chapter's outline (just first few lines for continuity)."""
    next_entry = extract_chapter_outline(outline_text, chapter_num + 1)
    if next_entry == "(not found)":
        return "(final chapter)"
    lines = next_entry.split('\n')[:10]
    return '\n'.join(lines)

def main():
    chapter_num = int(sys.argv[1])
    
    # Load all context
    voice = load_file(SETTINGS.voice_path)
    world = load_file(SETTINGS.world_path)
    characters = load_file(SETTINGS.characters_path)
    outline = load_file(SETTINGS.outline_path)
    canon = load_file(SETTINGS.canon_path)
    
    # Load memory context
    MEMORY_DIR = SETTINGS.memory_dir
    char_states = render_char_states_for_prompt(load_char_states(MEMORY_DIR / "char_states.json"))
    story_summary = render_story_summary_for_prompt(load_story_summary(MEMORY_DIR / "story_summary.json"))
    discovered_lore = render_discovered_lore_for_prompt(load_discovered_lore(MEMORY_DIR / "discovered_lore.json"))
    
    # Chapter-specific context
    chapter_outline = extract_chapter_outline(outline, chapter_num)
    next_chapter = extract_next_chapter_outline(outline, chapter_num)
    
    # Previous chapter (if exists)
    prev_path = CHAPTERS_DIR / f"ch_{chapter_num - 1:02d}.md"
    if prev_path.exists():
        prev_text = prev_path.read_text()
        prev_tail = prev_text[-2000:] if len(prev_text) > 2000 else prev_text
    else:
        prev_tail = "(first chapter -- no previous)"
    
    prompt = build_draft_chapter_prompt(
        chapter_num=chapter_num,
        voice=voice,
        chapter_outline=chapter_outline,
        next_chapter=next_chapter,
        prev_tail=prev_tail,
        world=world,
        characters=characters,
        char_states=char_states,
        story_summary=story_summary,
        discovered_lore=discovered_lore,
    )

    print(f"Drafting Chapter {chapter_num}...", file=sys.stderr)
    result = CLIENT.complete(
        model=SETTINGS.writer_model,
        system=DRAFT_CHAPTER_SYSTEM_PROMPT,
        prompt=prompt,
        max_tokens=8000,
        temperature=0.8,
    )
    
    # Save
    CHAPTERS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = CHAPTERS_DIR / f"ch_{chapter_num:02d}.md"
    out_path.write_text(result)
    print(f"Saved to {out_path}", file=sys.stderr)
    print(f"Word count: {len(result.split())}", file=sys.stderr)
    print(result)

if __name__ == "__main__":
    main()
