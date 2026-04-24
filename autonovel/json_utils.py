#!/usr/bin/env python3
"""Utilities for parsing structured model output."""

from __future__ import annotations

import json
import re


def parse_json_response(text: str):
    """Extract a JSON object or array from a model response."""
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```\w*\n?", "", text)
        text = re.sub(r"\n?```$", "", text)

    start_obj = text.find("{")
    start_arr = text.find("[")
    starts = [idx for idx in (start_obj, start_arr) if idx != -1]
    if not starts:
        raise ValueError("No JSON object or array found in response")

    start = min(starts)
    open_char = text[start]
    close_char = "}" if open_char == "{" else "]"

    try:
        return json.loads(text[start:], strict=False)
    except json.JSONDecodeError:
        pass

    depth = 0
    in_string = False
    escape = False
    for idx in range(start, len(text)):
        char = text[idx]
        if escape:
            escape = False
            continue
        if char == "\\" and in_string:
            escape = True
            continue
        if char == '"' and not escape:
            in_string = not in_string
            continue
        if in_string:
            continue
        if char == open_char:
            depth += 1
        elif char == close_char:
            depth -= 1
            if depth == 0:
                return json.loads(text[start : idx + 1], strict=False)

    raise ValueError("Could not parse JSON payload from response")
