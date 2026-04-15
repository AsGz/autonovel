#!/usr/bin/env python3
"""Generate outline.md from seed + world + characters + mystery + craft."""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")

WRITER_MODEL = os.environ.get("AUTONOVEL_WRITER_MODEL", "claude-sonnet-4-6")
API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
API_BASE = os.environ.get("AUTONOVEL_API_BASE_URL", "https://api.anthropic.com")

def call_writer(prompt, max_tokens=8000):
    import httpx
    headers = {
        "x-api-key": API_KEY,
        "anthropic-version": "2023-06-01",
        "anthropic-beta": "context-1m-2025-08-07",
        "content-type": "application/json",
    }
    payload = {
        "model": WRITER_MODEL,
        "max_tokens": max_tokens,
        "temperature": 0.5,
        "system": (
            "You are a novel architect with deep knowledge of Save the Cat beats, "
            "Sanderson's plotting principles, Dan Harmon's Story Circle, and MICE Quotient. "
            "You build outlines that an author can draft from without inventing structure "
            "on the fly. Every chapter has beats, emotional arc, and try-fail cycle type. "
            "You never use AI slop words. You write in clean, direct prose."
        ),
        "messages": [{"role": "user", "content": prompt}],
    }
    resp = httpx.post(f"{API_BASE}/v1/messages", headers=headers, json=payload, timeout=1800)
    if resp.status_code != 200:
        print(f"HTTP Error {resp.status_code}: {resp.text}", file=sys.stderr)
    resp.raise_for_status()
    return resp.json()["content"][0]["text"]

seed = (BASE_DIR / "seed.txt").read_text()
world = (BASE_DIR / "world.md").read_text()
characters = (BASE_DIR / "characters.md").read_text()
mystery = (BASE_DIR / "MYSTERY.md").read_text()
craft = (BASE_DIR / "CRAFT.md").read_text()

# Voice Part 2 only
voice = (BASE_DIR / "voice.md").read_text()
voice_lines = voice.split('\n')
part2_start = next(i for i, l in enumerate(voice_lines) if 'Part 2' in l)
voice_part2 = '\n'.join(voice_lines[part2_start:])

prompt1 = f"""Build PART 1 (Act I and Act II, approx. Chapters 1-12) of a chapter outline for this fantasy novel. Target for the FULL novel is 22-26 chapters. You are ONLY generating the first half right now.

SEED CONCEPT:
{seed}

THE CENTRAL MYSTERY (author's eyes only):
{mystery}

WORLD BIBLE:
{world}

CHARACTER REGISTRY:
{characters}

VOICE (tone and register):
{voice_part2}

CRAFT REFERENCE:
{craft}

BUILD THE OUTLINE WITH:

## Act Structure
Map out Act I (0-23%) and Act II Part 1 (23-50%).
State the percentage marks for the key novel.

## Chapter-by-Chapter Outline (Chapters 1 to 12 ONLY)

For EACH chapter, provide:
### Ch N: [Title]
- **POV:** (Main character, third-person limited)
- **Location:** Which districts/locations
- **Save the Cat beat:** Which beat this chapter serves
- **% mark:** Where this falls in the novel
- **Emotional arc:** Starting emotion → ending emotion
- **Try-fail cycle:** Yes-but / No-and / No-but / Yes-and
- **Beats:** 3-5 specific scene beats that must happen
- **Plants:** Foreshadowing elements planted in this chapter
- **Payoffs:** Foreshadowing elements that pay off here
- **Character movement:** What changes for the protagonist
- **The lie:** How the protagonist's lie is reinforced or challenged
- **~Word count target:** for pacing

KEY PLOT ARCHITECTURE (PART 1):
Act I (Ch 1-6ish): Establish the protagonist's world, their pain, the setting, and their relationships. Plant the mystery early. Catalyst: an inciting incident forces the protagonist to act.
Act II Part 1 (Ch 7-12ish): Investigation or exploration. Midpoint: A false victory or defeat.

CONSTRAINTS:
- At least 2 chapters in this part should be "quiet"
- Vary the try-fail types: 60%+ should be "yes-but" or "no-and"
"""

print("Calling writer model (Part 1 - Chapters 1-12)...", file=sys.stderr)
part1_result = call_writer(prompt1, max_tokens=6000)

prompt2 = f"""Now, build PART 2 (Act II Part 2 and Act III, approx. Chapters 13 to End) AND the Foreshadowing Ledger for the fantasy novel outline.

PART 1 OF THE OUTLINE (For Context):
{part1_result}

SEED CONCEPT:
{seed}

THE CENTRAL MYSTERY:
{mystery}

WORLD BIBLE:
{world}

CHARACTER REGISTRY:
{characters}

BUILD PART 2 OF THE OUTLINE WITH:

## Act Structure
Map out Act II Part 2 (50-77%) and Act III (77-100%).

## Chapter-by-Chapter Outline (Chapters 13 to the End ONLY)
(Use the exact same format as Part 1 for each chapter)

## Foreshadowing Ledger
A table tracking every planted thread across BOTH Part 1 and Part 2:
| Thread | Planted (Ch) | Reinforced (Ch) | Payoff (Ch) | Type |
Include at LEAST 15 threads. Types: object, dialogue, action, symbolic, structural.

KEY PLOT ARCHITECTURE (PART 2):
Act II Part 2 (Ch 13-18ish): Pressure mounts. The antagonists close in. Secrets begin to surface. All Is Lost: The protagonist faces their darkest moment.
Act III (Ch 19-24ish): The protagonist understands the core truth and must make a choice. The climax plays out using the established rules and magic system. The resolution shows the aftermath.

CONSTRAINTS:
- The climax must be mechanically resolvable using established magic system rules
- The Stability Trap: bad things must stay bad. Not everything resolves cleanly.
"""

print("Calling writer model (Part 2 - Chapters 13 to End + Ledger)...", file=sys.stderr)
part2_result = call_writer(prompt2, max_tokens=6000)

print(part1_result)
print("\n" + part2_result)
