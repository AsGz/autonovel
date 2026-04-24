"""File loading helpers for evaluation."""

from __future__ import annotations

import glob
import re
from pathlib import Path

from autonovel.config import get_settings

SETTINGS = get_settings()


def load_file(path):
    """Load a text file, returning an empty string when it is absent."""
    try:
        return Path(path).read_text()
    except FileNotFoundError:
        return ""


def load_layer_files():
    """Load all planning layer files used by the evaluator."""
    return {
        "voice": load_file(SETTINGS.voice_path),
        "world": load_file(SETTINGS.world_path),
        "characters": load_file(SETTINGS.characters_path),
        "outline": load_file(SETTINGS.outline_path),
        "canon": load_file(SETTINGS.canon_path),
    }


def load_chapter(chapter_num: int):
    """Load a single generated chapter."""
    return load_file(SETTINGS.chapters_dir / f"ch_{chapter_num:02d}.md")


def load_all_chapters():
    """Load all generated chapter files in numeric order."""
    chapters = {}
    for path in sorted(glob.glob(str(SETTINGS.chapters_dir / "ch_*.md"))):
        match = re.search(r"ch_(\d+)", path)
        if not match:
            continue
        chapters[int(match.group(1))] = Path(path).read_text()
    return chapters
