#!/usr/bin/env python3
"""Generate canon.md by extracting all hard facts from world.md + characters.md."""
import sys

from autonovel.config import get_settings
from autonovel.llm import AnthropicClient
from autonovel.prompts import CANON_SYSTEM_PROMPT, build_canon_prompt

SETTINGS = get_settings()
BASE_DIR = SETTINGS.base_dir
CLIENT = AnthropicClient()

world = SETTINGS.world_path.read_text()
characters = SETTINGS.characters_path.read_text()
seed = SETTINGS.seed_path.read_text()

prompt = build_canon_prompt(seed=seed, world=world, characters=characters)

print("Calling writer model...", file=sys.stderr)
result = CLIENT.complete(
    model=SETTINGS.writer_model,
    system=CANON_SYSTEM_PROMPT,
    prompt=prompt,
    max_tokens=8000,
    temperature=0.2,
)
print(result)
