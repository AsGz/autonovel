"""Small schema validation helpers for model-produced structures."""

from __future__ import annotations

from collections.abc import Mapping


class SchemaValidationError(ValueError):
    """Raised when model output does not satisfy the expected lightweight schema."""


def require_mapping(value, label: str) -> Mapping:
    if not isinstance(value, Mapping):
        raise SchemaValidationError(f"{label} must be an object")
    return value


def require_list(value, label: str) -> list:
    if not isinstance(value, list):
        raise SchemaValidationError(f"{label} must be a list")
    return value


def require_int(value, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise SchemaValidationError(f"{label} must be an integer")
    return value


def require_number(value, label: str) -> int | float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise SchemaValidationError(f"{label} must be a number")
    return value


def require_str(value, label: str, *, allow_empty: bool = False) -> str:
    if not isinstance(value, str):
        raise SchemaValidationError(f"{label} must be a string")
    if not allow_empty and not value.strip():
        raise SchemaValidationError(f"{label} must not be empty")
    return value


def validate_memory_payload(payload: Mapping) -> dict:
    """Validate the full update_memory.py model response."""
    payload = require_mapping(payload, "memory payload")
    char_states = validate_char_states(payload.get("char_states"))
    story_summary = validate_story_summary(payload.get("story_summary"))
    discovered_lore = validate_discovered_lore(payload.get("discovered_lore"))
    chapter_summary = validate_chapter_summary(payload.get("chapter_summary"))
    events = validate_events(payload.get("events"))
    return {
        "char_states": char_states,
        "story_summary": story_summary,
        "discovered_lore": discovered_lore,
        "chapter_summary": chapter_summary,
        "events": events,
    }


def validate_char_states(value) -> dict:
    value = require_mapping(value, "char_states")
    require_int(value.get("schema_version"), "char_states.schema_version")
    require_int(value.get("chapter"), "char_states.chapter")
    characters = require_list(value.get("characters"), "char_states.characters")
    for index, item in enumerate(characters):
        item = require_mapping(item, f"char_states.characters[{index}]")
        require_str(item.get("name"), f"char_states.characters[{index}].name")
        require_int(item.get("last_seen_chapter"), f"char_states.characters[{index}].last_seen_chapter")
        require_str(item.get("current_location"), f"char_states.characters[{index}].current_location")
        require_str(item.get("emotional_state"), f"char_states.characters[{index}].emotional_state")
        require_str(item.get("physical_state"), f"char_states.characters[{index}].physical_state")
        require_str(item.get("active_goal"), f"char_states.characters[{index}].active_goal")
        require_mapping(item.get("key_relationships"), f"char_states.characters[{index}].key_relationships")
        require_list(item.get("open_threads"), f"char_states.characters[{index}].open_threads")
    return dict(value)


def validate_story_summary(value) -> dict:
    value = require_mapping(value, "story_summary")
    require_int(value.get("schema_version"), "story_summary.schema_version")
    require_int(value.get("chapter"), "story_summary.chapter")
    for field in ["recent_summary", "global_summary"]:
        items = require_list(value.get(field), f"story_summary.{field}")
        for index, item in enumerate(items):
            require_str(item, f"story_summary.{field}[{index}]")
    return dict(value)


def validate_discovered_lore(value) -> dict:
    value = require_mapping(value, "discovered_lore")
    require_int(value.get("schema_version"), "discovered_lore.schema_version")
    require_int(value.get("chapter"), "discovered_lore.chapter")
    entries = require_list(value.get("entries"), "discovered_lore.entries")
    for index, item in enumerate(entries):
        item = require_mapping(item, f"discovered_lore.entries[{index}]")
        require_str(item.get("topic"), f"discovered_lore.entries[{index}].topic")
        require_str(item.get("fact"), f"discovered_lore.entries[{index}].fact")
        require_int(item.get("first_revealed_chapter"), f"discovered_lore.entries[{index}].first_revealed_chapter")
        require_str(item.get("status"), f"discovered_lore.entries[{index}].status")
    return dict(value)


def validate_chapter_summary(value) -> dict:
    value = require_mapping(value, "chapter_summary")
    require_int(value.get("chapter"), "chapter_summary.chapter")
    require_str(value.get("title"), "chapter_summary.title", allow_empty=True)
    items = require_list(value.get("summary_points"), "chapter_summary.summary_points")
    for index, item in enumerate(items):
        require_str(item, f"chapter_summary.summary_points[{index}]")
    return dict(value)


def validate_events(value) -> list[dict]:
    events = require_list(value, "events")
    for index, item in enumerate(events):
        item = require_mapping(item, f"events[{index}]")
        require_int(item.get("chapter"), f"events[{index}].chapter")
        require_str(item.get("actor"), f"events[{index}].actor")
        require_str(item.get("event_type"), f"events[{index}].event_type")
        require_str(item.get("summary"), f"events[{index}].summary")
        require_str(item.get("impact"), f"events[{index}].impact")
    return [dict(item) for item in events]


READER_PANEL_FIELDS = [
    "momentum_loss",
    "earned_ending",
    "cut_candidate",
    "missing_scene",
    "thinnest_character",
    "best_scene",
    "worst_scene",
    "would_recommend",
    "haunts_you",
    "next_book",
]


def validate_reader_panel_answer(value) -> dict:
    """Validate one persona's reader-panel answer."""
    value = require_mapping(value, "reader panel answer")
    for field in READER_PANEL_FIELDS:
        require_str(value.get(field), f"reader_panel.{field}", allow_empty=True)
    return dict(value)


def validate_reader_panel_results(value) -> dict:
    """Validate the reader-panel result map keyed by persona."""
    value = require_mapping(value, "reader panel results")
    return {
        str(reader_key): validate_reader_panel_answer(answer)
        for reader_key, answer in value.items()
    }


def validate_compare_result(value) -> dict:
    """Validate one chapter head-to-head comparison result."""
    value = require_mapping(value, "compare result")
    if "winner_chapter" in value:
        winner = value.get("winner_chapter")
    elif "winner" in value:
        winner = value.get("winner")
    else:
        raise SchemaValidationError("compare result must include winner_chapter or winner")

    if not isinstance(winner, (str, int)) or isinstance(winner, bool):
        raise SchemaValidationError("compare result winner must be a string or integer")

    require_str(value.get("margin"), "compare result.margin", allow_empty=True)
    return dict(value)


def validate_foundation_eval_result(value) -> dict:
    """Validate the minimal shape needed from foundation evaluation."""
    value = require_mapping(value, "foundation eval result")
    normalized = dict(value)
    if "overall_score" not in normalized:
        scores = _collect_nested_scores(normalized)
        if scores:
            normalized["overall_score"] = round(sum(scores) / len(scores), 2)
    require_number(normalized.get("overall_score"), "foundation_eval.overall_score")
    if "lore_score" not in normalized:
        lore_scores = _collect_nested_scores(
            normalized,
            preferred_keys={"world_depth", "magic_rules", "lore_interconnection", "internal_consistency"},
        )
        if lore_scores:
            normalized["lore_score"] = round(sum(lore_scores) / len(lore_scores), 2)
    if "lore_score" in normalized:
        require_number(normalized.get("lore_score"), "foundation_eval.lore_score")
    return normalized


def validate_chapter_eval_result(value) -> dict:
    """Validate the minimal shape needed from chapter evaluation."""
    value = require_mapping(value, "chapter eval result")
    normalized = dict(value)
    if "overall_score" not in normalized:
        scores = _collect_nested_scores(normalized)
        if scores:
            normalized["overall_score"] = round(sum(scores) / len(scores), 2)
    require_number(normalized.get("overall_score"), "chapter_eval.overall_score")
    return normalized


def validate_full_eval_result(value) -> dict:
    """Validate the minimal shape needed from full-novel evaluation."""
    value = require_mapping(value, "full eval result")
    normalized = dict(value)
    if "novel_score" not in normalized and "overall_score" not in normalized:
        scores = _collect_nested_scores(normalized)
        if scores:
            normalized["novel_score"] = round(sum(scores) / len(scores), 2)
    if "novel_score" in normalized:
        require_number(normalized.get("novel_score"), "full_eval.novel_score")
    elif "overall_score" in normalized:
        require_number(normalized.get("overall_score"), "full_eval.overall_score")
    else:
        raise SchemaValidationError("full eval result must include novel_score or overall_score")
    return normalized


def _collect_nested_scores(value: Mapping, preferred_keys: set[str] | None = None) -> list[int | float]:
    scores = []
    for key, item in value.items():
        if preferred_keys is not None and key not in preferred_keys:
            continue
        if isinstance(item, Mapping) and isinstance(item.get("score"), (int, float)) and not isinstance(item.get("score"), bool):
            scores.append(item["score"])
    return scores
