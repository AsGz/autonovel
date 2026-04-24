#!/usr/bin/env python3
"""Revision chapter generator. Rewrites a chapter from a specific revision brief."""
import sys
from pathlib import Path

from autonovel.config import get_settings
from autonovel.llm import AnthropicClient
from autonovel.prompts import REVISION_SYSTEM_PROMPT, build_revision_prompt

SETTINGS = get_settings()
BASE_DIR = SETTINGS.base_dir
CHAPTERS_DIR = SETTINGS.chapters_dir
CLIENT = AnthropicClient()

def main():
    ch_num = int(sys.argv[1])
    brief_file = sys.argv[2]
    
    voice = SETTINGS.voice_path.read_text()
    characters = SETTINGS.characters_path.read_text()
    world = SETTINGS.world_path.read_text()
    brief = Path(brief_file).read_text()
    
    # Load adjacent chapters for continuity
    prev_path = CHAPTERS_DIR / f"ch_{ch_num - 1:02d}.md"
    next_path = CHAPTERS_DIR / f"ch_{ch_num + 1:02d}.md"
    prev_tail = prev_path.read_text()[-2000:] if prev_path.exists() else "(first chapter)"
    next_head = next_path.read_text()[:1500] if next_path.exists() else "(last chapter)"
    
    # Load old version if exists
    old_path = CHAPTERS_DIR / f"ch_{ch_num:02d}.md"
    old_text = old_path.read_text() if old_path.exists() else "(no existing draft)"
    
    prompt = build_revision_prompt(
        chapter_num=ch_num,
        brief=brief,
        voice=voice,
        characters=characters,
        world=world,
        prev_tail=prev_tail,
        next_head=next_head,
        old_text=old_text,
    )

    print(f"Rewriting Chapter {ch_num}...", file=sys.stderr)
    result = CLIENT.complete(
        model=SETTINGS.writer_model,
        system=REVISION_SYSTEM_PROMPT,
        prompt=prompt,
        max_tokens=8000,
        temperature=0.8,
    )
    
    CHAPTERS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = CHAPTERS_DIR / f"ch_{ch_num:02d}.md"
    out_path.write_text(result)
    print(f"Saved to {out_path}", file=sys.stderr)
    print(f"Word count: {len(result.split())}", file=sys.stderr)

if __name__ == "__main__":
    main()
