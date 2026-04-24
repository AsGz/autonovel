"""Run manifest helpers for pipeline observability."""

from __future__ import annotations

import json
from datetime import datetime

from autonovel.config import get_settings
from autonovel.prompts import PROMPT_VERSION

SETTINGS = get_settings()


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _run_id():
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def _state_snapshot(state: dict) -> dict:
    return {
        "phase": state.get("phase"),
        "current_focus": state.get("current_focus"),
        "iteration": state.get("iteration"),
        "foundation_score": state.get("foundation_score"),
        "chapters_drafted": state.get("chapters_drafted"),
        "chapters_total": state.get("chapters_total"),
        "novel_score": state.get("novel_score"),
        "revision_cycle": state.get("revision_cycle"),
    }


def start_manifest(args, phases: list[str], state: dict) -> tuple[dict, object]:
    """Create and persist a manifest for this pipeline run."""
    run_id = _run_id()
    run_dir = SETTINGS.runs_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema_version": 1,
        "run_id": run_id,
        "status": "running",
        "started_at": _now(),
        "completed_at": None,
        "phases": phases,
        "args": {
            "from_scratch": bool(getattr(args, "from_scratch", False)),
            "keep_outputs": bool(getattr(args, "keep_outputs", False)),
            "phase": getattr(args, "phase", None),
            "max_cycles": getattr(args, "max_cycles", None),
        },
        "models": {
            "writer": SETTINGS.writer_model,
            "judge": SETTINGS.judge_model,
        },
        "prompt_version": PROMPT_VERSION,
        "paths": {
            "project_dir": str(SETTINGS.project_dir),
            "outputs_dir": str(SETTINGS.outputs_dir),
            "debug_prompts_dir": str(SETTINGS.debug_prompts_dir),
            "memory_dir": str(SETTINGS.memory_dir),
        },
        "initial_state": _state_snapshot(state),
        "final_state": None,
        "error": None,
    }
    path = run_dir / "manifest.json"
    write_manifest(path, manifest)
    return manifest, path


def finish_manifest(path, manifest: dict, state: dict, *, status: str = "complete", error: str | None = None):
    """Update the manifest after the pipeline exits."""
    manifest["status"] = status
    manifest["completed_at"] = _now()
    manifest["final_state"] = _state_snapshot(state)
    manifest["error"] = error
    write_manifest(path, manifest)


def write_manifest(path, manifest: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
