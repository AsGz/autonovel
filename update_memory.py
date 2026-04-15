#!/usr/bin/env python3
"""
update_memory.py — Extracts memory from a newly drafted chapter and updates the memory bank.
Usage: python update_memory.py <chapter_number>
"""
import os
import re
import sys
import json
from pathlib import Path
from dotenv import load_dotenv
import httpx

BASE_DIR = Path(__file__).parent
MEMORY_DIR = BASE_DIR / "memory"
CHAPTERS_DIR = BASE_DIR / "chapters"

load_dotenv(BASE_DIR / ".env")

WRITER_MODEL = os.environ.get("AUTONOVEL_WRITER_MODEL", "claude-sonnet-4-6")
API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
API_BASE = os.environ.get("AUTONOVEL_API_BASE_URL", "https://api.anthropic.com")

def call_writer(prompt, max_tokens=6000):
    headers = {
        "x-api-key": API_KEY,
        "anthropic-version": "2023-06-01",
        "anthropic-beta": "context-1m-2025-08-07",
        "content-type": "application/json",
    }
    payload = {
        "model": WRITER_MODEL,
        "max_tokens": max_tokens,
        "temperature": 0.3, # Low temperature for memory extraction
        "system": (
            "You are a narrative memory manager for a fantasy novel. "
            "Your job is to read the latest chapter and update the ongoing memory documents: "
            "Character States (JSON), Story Summary (Markdown), and Discovered Lore (Markdown). "
            "Be concise, accurate, and focus only on the most important story-driving elements."
        ),
        "messages": [{"role": "user", "content": prompt}],
    }
    resp = httpx.post(f"{API_BASE}/v1/messages", headers=headers, json=payload, timeout=1800)
    
    if resp.status_code != 200:
        print(f"HTTP Error {resp.status_code}: {resp.text}", file=sys.stderr)
        
    resp.raise_for_status()
    return resp.json()["content"][0]["text"]

def load_file(path, default=""):
    try:
        return Path(path).read_text(encoding='utf-8')
    except FileNotFoundError:
        return default

def save_file(path, content):
    Path(path).write_text(content, encoding='utf-8')

def main():
    if len(sys.argv) < 2:
        print("Usage: python update_memory.py <chapter_number>")
        sys.exit(1)
        
    chapter_num = int(sys.argv[1])
    chapter_file = CHAPTERS_DIR / f"ch_{chapter_num:02d}.md"
    
    if not chapter_file.exists():
        print(f"Error: Chapter file {chapter_file} not found.")
        sys.exit(1)
        
    MEMORY_DIR.mkdir(exist_ok=True)
    
    char_states_file = MEMORY_DIR / "char_states.json"
    story_summary_file = MEMORY_DIR / "story_summary.md"
    discovered_lore_file = MEMORY_DIR / "discovered_lore.md"
    
    char_states = load_file(char_states_file, "{\n  \"characters\": []\n}")
    story_summary = load_file(story_summary_file, "## Story Summary\n\n")
    discovered_lore = load_file(discovered_lore_file, "## Discovered Lore\n\n")
    chapter_text = load_file(chapter_file)
    characters_def = load_file(BASE_DIR / "characters.md")
    
    prompt = f"""We just finished Chapter {chapter_num}. Here is the text of the chapter:

<chapter_text>
{chapter_text}
</chapter_text>

Here is the master characters definition (for reference):
<characters_def>
{characters_def}
</characters_def>

Here is the CURRENT state of our memory files BEFORE this chapter:

<current_char_states>
{char_states}
</current_char_states>

<current_story_summary>
{story_summary}
</current_story_summary>

<current_discovered_lore>
{discovered_lore}
</current_discovered_lore>

Based ONLY on the events in Chapter {chapter_num}, please UPDATE these memories.

1. char_states: Update character physical locations, emotional states, injuries, or key relationships that changed in this chapter. Format as JSON.
2. story_summary: Append 2-3 concise bullet points summarizing the main plot progression of Chapter {chapter_num}.
3. discovered_lore: Append any NEW rules of magic, world facts, or secrets revealed in this chapter.

Output EXACTLY in the following format (including the XML tags):

<char_states>
[Insert updated JSON here]
</char_states>

<story_summary>
[Insert updated full Markdown here, including previous summaries + new bullets]
</story_summary>

<discovered_lore>
[Insert updated full Markdown here, including previous lore + new facts]
</discovered_lore>
"""

    print(f"Updating memory for Chapter {chapter_num}...", file=sys.stderr)
    result = call_writer(prompt)
    
    # Parse the result
    char_states_match = re.search(r'<char_states>\s*(.*?)\s*</char_states>', result, re.DOTALL)
    story_summary_match = re.search(r'<story_summary>\s*(.*?)\s*</story_summary>', result, re.DOTALL)
    discovered_lore_match = re.search(r'<discovered_lore>\s*(.*?)\s*</discovered_lore>', result, re.DOTALL)
    
    if char_states_match:
        try:
            # Validate JSON
            json.loads(char_states_match.group(1))
            save_file(char_states_file, char_states_match.group(1))
            print("Successfully updated char_states.json", file=sys.stderr)
        except json.JSONDecodeError:
            print("Warning: Failed to parse char_states as JSON. Skipping update.", file=sys.stderr)
    else:
        print("Warning: <char_states> tag not found in LLM response.", file=sys.stderr)
        
    if story_summary_match:
        save_file(story_summary_file, story_summary_match.group(1))
        print("Successfully updated story_summary.md", file=sys.stderr)
    else:
        print("Warning: <story_summary> tag not found in LLM response.", file=sys.stderr)
        
    if discovered_lore_match:
        save_file(discovered_lore_file, discovered_lore_match.group(1))
        print("Successfully updated discovered_lore.md", file=sys.stderr)
    else:
        print("Warning: <discovered_lore> tag not found in LLM response.", file=sys.stderr)

if __name__ == "__main__":
    main()
