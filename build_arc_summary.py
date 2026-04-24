#!/usr/bin/env python3
"""Build a condensed arc summary for full-novel evaluation."""
import re

from autonovel.config import get_settings
from autonovel.llm import AnthropicClient
from autonovel.prompts import BUILD_ARC_SUMMARY_SYSTEM_PROMPT, build_arc_summary_prompt

SETTINGS = get_settings()
BASE_DIR = SETTINGS.base_dir
CHAPTERS_DIR = SETTINGS.chapters_dir
CLIENT = AnthropicClient()

def extract_key_passages(text):
    """Get opening, closing, and best dialogue from a chapter."""
    words = text.split()
    opening = ' '.join(words[:150])
    closing = ' '.join(words[-150:])
    
    # Extract dialogue lines (matching Chinese and English quotes)
    dialogue = re.findall(r'["“”「」]([^"“”「」]{20,})["“”「」]', text)
    # Pick up to 3 longest dialogue lines
    dialogue.sort(key=len, reverse=True)
    top_dialogue = dialogue[:3]
    
    return opening, closing, top_dialogue

def main():
    summaries = []
    
    total_chapters = len(list(CHAPTERS_DIR.glob("ch_*.md")))
    if total_chapters == 0:
        print("No chapters found.")
        return

    for ch in range(1, total_chapters + 1):
        path = CHAPTERS_DIR / f"ch_{ch:02d}.md"
        text = path.read_text()
        wc = len(text.split())
        opening, closing, dialogue = extract_key_passages(text)
        
        # Get a 100-word summary from the model
        summary = CLIENT.complete(
            model=SETTINGS.writer_model,
            system=BUILD_ARC_SUMMARY_SYSTEM_PROMPT,
            prompt=build_arc_summary_prompt(ch=ch, text=text),
            max_tokens=200,
            temperature=0.1,
        )
        
        entry = f"""### Chapter {ch} ({wc} words)
**Summary:** {summary}

**Opening:** {opening}...

**Closing:** ...{closing}

**Key dialogue:**
"""
        for d in dialogue:
            entry += f'> "{d}"\n\n'
        
        summaries.append(entry)
        print(f"Ch {ch}: summarized ({wc}w)")
    
    # Calculate total word count
    total_wc = sum(len((CHAPTERS_DIR / f"ch_{c:02d}.md").read_text().split()) for c in range(1, total_chapters + 1))
    
    # Assemble
    full = f"""# NOVEL ARC SUMMARY
## Full-Arc Summary for Reader Panel

This document contains chapter summaries, opening/closing passages,
and key dialogue for all chapters. Total novel: {total_wc:,} words.

---

"""
    full += '\n---\n\n'.join(summaries)
    
    out_path = SETTINGS.arc_summary_path
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(full)
    print(f"\nSaved to {out_path} ({len(full.split())} words)")

if __name__ == "__main__":
    main()
