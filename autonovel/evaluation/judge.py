"""LLM-backed novel evaluation."""

from __future__ import annotations

import re

from autonovel.config import get_settings
from autonovel.json_utils import parse_json_response
from autonovel.llm import AnthropicClient
from autonovel.prompts import (
    CHAPTER_PROMPT,
    FOUNDATION_PROMPT,
    FULL_NOVEL_PROMPT,
    JUDGE_SYSTEM_PROMPT,
)
from autonovel.schema import (
    validate_chapter_eval_result,
    validate_foundation_eval_result,
    validate_full_eval_result,
)

from .io import load_all_chapters, load_chapter, load_layer_files
from .mechanical import slop_score

SETTINGS = get_settings()
CLIENT = AnthropicClient()


def call_judge(prompt, max_tokens=2000):
    """Call the Anthropic judge LLM and return its response text."""
    return CLIENT.complete(
        model=SETTINGS.judge_model,
        system=JUDGE_SYSTEM_PROMPT,
        prompt=prompt,
        max_tokens=max_tokens,
        temperature=0.3,
    )


def evaluate_foundation():
    layers = load_layer_files()
    prompt = FOUNDATION_PROMPT.format(**layers)
    raw = call_judge(prompt, max_tokens=8000)
    return validate_foundation_eval_result(parse_json_response(raw))


def evaluate_chapter(chapter_num):
    layers = load_layer_files()
    chapter_text = load_chapter(chapter_num)
    if not chapter_text.strip():
        return {
            "error": f"Chapter {chapter_num} is empty or missing",
            "overall_score": 0.0,
        }

    outline = layers["outline"]
    chapter_pattern = rf"###\s*(?:Ch|第)\s*{chapter_num}\b.*?(?=###\s*(?:Ch|第)\s*\d|## Act|## 伏笔账本|## Foreshadowing|$)"
    chapter_match = re.search(chapter_pattern, outline, re.DOTALL)
    chapter_outline = chapter_match.group(0) if chapter_match else "(outline entry not found)"

    prev_text = load_chapter(chapter_num - 1) if chapter_num > 1 else "(first chapter)"
    prev_tail = prev_text[-3000:] if len(prev_text) > 3000 else prev_text

    prompt = CHAPTER_PROMPT.format(
        voice=layers["voice"],
        world=layers["world"][:4000],
        characters=layers["characters"],
        canon=layers["canon"],
        chapter_outline=chapter_outline,
        prev_chapter_tail=prev_tail,
        chapter_text=chapter_text,
    )
    raw = call_judge(prompt, max_tokens=8000)
    result = validate_chapter_eval_result(parse_json_response(raw))

    slop = slop_score(chapter_text)
    result["slop"] = slop
    if "overall_score" in result:
        adjusted = max(0, result["overall_score"] - slop["slop_penalty"])
        result["raw_judge_score"] = result["overall_score"]
        result["overall_score"] = round(adjusted, 2)

    return result


def evaluate_full():
    layers = load_layer_files()
    chapters = load_all_chapters()

    if not chapters:
        return {"error": "No chapters found", "novel_score": 0.0}

    summaries = []
    for num in sorted(chapters.keys()):
        text = chapters[num]
        word_count = len(text.split())
        head = text[:500]
        tail = text[-500:] if len(text) > 500 else ""
        summaries.append(
            f"Chapter {num} ({word_count} words):\n"
            f"  Opening: {head}...\n"
            f"  Closing: ...{tail}\n"
        )

    prompt = FULL_NOVEL_PROMPT.format(
        voice=layers["voice"],
        world_summary=layers["world"][:3000],
        characters=layers["characters"],
        outline=layers["outline"],
        chapter_summaries="\n".join(summaries),
    )
    raw = call_judge(prompt)
    return validate_full_eval_result(parse_json_response(raw))
