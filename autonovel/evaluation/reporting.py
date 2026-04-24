"""CLI reporting helpers for evaluation runs."""

from __future__ import annotations

import json
from datetime import datetime

from autonovel.config import get_settings

SETTINGS = get_settings()


def print_result(result: dict, score_key: str):
    """Print the same YAML-like summary expected by pipeline parsers."""
    print("---")
    if score_key in result:
        print(f"{score_key}: {result[score_key]}")
    for key, val in result.items():
        if key == score_key:
            continue
        if isinstance(val, dict):
            print(f"{key}: {val.get('score', 'N/A')} -- {val.get('note', '')}")
        else:
            print(f"{key}: {val}")


def save_eval_log(result: dict, mode: str):
    """Persist the full evaluation payload and return its path."""
    SETTINGS.eval_logs_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = SETTINGS.eval_logs_dir / f"{timestamp}_{mode}.json"
    with open(log_path, "w") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    return log_path
