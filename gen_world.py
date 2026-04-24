#!/usr/bin/env python3
"""One-shot world.md generator for foundation phase."""
import sys

from autonovel.config import get_settings
from autonovel.llm import AnthropicClient
from autonovel.prompts import WORLD_SYSTEM_PROMPT, build_world_prompt

SETTINGS = get_settings()
BASE_DIR = SETTINGS.base_dir
DOCS_DIR = SETTINGS.docs_dir
CLIENT = AnthropicClient()

seed = SETTINGS.seed_path.read_text()
voice = SETTINGS.voice_path.read_text()
craft = (DOCS_DIR / "CRAFT.md").read_text()

# Extract voice Part 2 only (the novel-specific voice)
voice_lines = voice.split('\n')
part2_start = next(i for i, l in enumerate(voice_lines) if 'Part 2' in l)
voice_part2 = '\n'.join(voice_lines[part2_start:])

prompt = build_world_prompt(seed=seed, voice_part2=voice_part2)

print("Calling writer model...", file=sys.stderr)
result = CLIENT.complete(
    model=SETTINGS.writer_model,
    system=WORLD_SYSTEM_PROMPT,
    prompt=prompt,
    max_tokens=8000,
    temperature=0.7,
)
print(result)
