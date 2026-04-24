#!/usr/bin/env python3
"""One-shot characters.md generator for foundation phase."""
import sys

from autonovel.config import get_settings
from autonovel.llm import AnthropicClient
from autonovel.prompts import CHARACTERS_SYSTEM_PROMPT, build_characters_prompt

SETTINGS = get_settings()
BASE_DIR = SETTINGS.base_dir
CLIENT = AnthropicClient()

seed = SETTINGS.seed_path.read_text()
world = SETTINGS.world_path.read_text()

# Voice Part 2 only
voice = SETTINGS.voice_path.read_text()
voice_lines = voice.split('\n')
part2_start = next(i for i, l in enumerate(voice_lines) if 'Part 2' in l)
voice_part2 = '\n'.join(voice_lines[part2_start:])

prompt = build_characters_prompt(seed=seed, world=world, voice_part2=voice_part2)

print("Calling writer model...", file=sys.stderr)
result = CLIENT.complete(
    model=SETTINGS.writer_model,
    system=CHARACTERS_SYSTEM_PROMPT,
    prompt=prompt,
    max_tokens=8000,
    temperature=0.7,
)
print(result)
