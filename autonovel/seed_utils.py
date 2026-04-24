"""Helpers for reading free-form seed documents."""

from __future__ import annotations

import re


def extract_seed_title(seed_text: str, default: str = "The Novel") -> str:
    """Extract a title from Markdown or legacy TITLE fields."""
    patterns = [
        r"^\s*#\s+(.+?)\s*$",
        r"^\s*标题\s*[:：]\s*(.+?)\s*$",
        r"^\s*TITLE\s*:\s*(.+?)\s*$",
    ]
    for pattern in patterns:
        match = re.search(pattern, seed_text, re.IGNORECASE | re.MULTILINE)
        if match:
            title = match.group(1).strip()
            if title:
                return title
    return default
