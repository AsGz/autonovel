#!/usr/bin/env python3
"""Shared configuration and path resolution for autonovel scripts."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"


def _resolve_workspace_file(base_dir: Path, project_dir: Path, filename: str) -> Path:
    """Prefer `project/<file>` when present, otherwise fall back to the legacy root path."""
    project_path = project_dir / filename
    legacy_path = base_dir / filename
    if project_path.exists():
        return project_path
    if legacy_path.exists():
        return legacy_path
    if project_dir.exists():
        return project_path
    return legacy_path


def _resolve_output_dir(base_dir: Path, outputs_dir: Path, dirname: str) -> Path:
    """Prefer `outputs/<dir>` when present, otherwise fall back to the legacy root path."""
    preferred = outputs_dir / dirname
    legacy = base_dir / dirname
    if preferred.exists():
        return preferred
    if legacy.exists():
        return legacy
    if outputs_dir.exists():
        return preferred
    return legacy


def _resolve_nested_output_dir(
    base_dir: Path,
    outputs_dir: Path,
    category: str,
    dirname: str,
) -> Path:
    """Prefer `outputs/<category>/<dir>`, then `outputs/<dir>`, then legacy root."""
    nested = outputs_dir / category / dirname
    direct = outputs_dir / dirname
    legacy = base_dir / dirname
    if nested.exists():
        return nested
    if direct.exists():
        return direct
    if legacy.exists():
        return legacy
    if (outputs_dir / category).exists():
        return nested
    if outputs_dir.exists():
        return direct
    return legacy


def _resolve_workspace_file_in_dir(base_dir: Path, dirname: str, filename: str) -> Path:
    """Resolve files in subdirectories such as outputs/final with a legacy root fallback."""
    preferred = base_dir / dirname / filename
    legacy = base_dir / filename
    if preferred.exists():
        return preferred
    if legacy.exists():
        return legacy
    if (base_dir / dirname).exists():
        return preferred
    return legacy


@dataclass(frozen=True)
class Settings:
    base_dir: Path
    docs_dir: Path
    project_dir: Path
    outputs_dir: Path
    drafts_dir: Path
    reports_dir: Path
    final_dir: Path
    media_dir: Path
    runs_dir: Path
    debug_prompts_dir: Path
    outline_chunks_dir: Path
    audiobook_dir: Path
    art_dir: Path
    seed_path: Path
    voice_path: Path
    world_path: Path
    characters_path: Path
    canon_path: Path
    outline_path: Path
    manuscript_path: Path
    arc_summary_path: Path
    state_file: Path
    results_file: Path
    chapters_dir: Path
    briefs_dir: Path
    edit_logs_dir: Path
    eval_logs_dir: Path
    memory_dir: Path
    anthropic_api_key: str
    anthropic_api_base_url: str
    anthropic_beta: str
    writer_model: str
    judge_model: str
    llm_timeout_seconds: int
    llm_max_retries: int
    llm_retry_backoff_seconds: float
    debug_prompts_enabled: bool
    fal_key: str
    elevenlabs_api_key: str


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Load environment-backed settings once for the current process."""
    load_dotenv(ENV_FILE)
    project_dir = BASE_DIR / "project"
    outputs_dir = BASE_DIR / "outputs"

    return Settings(
        base_dir=BASE_DIR,
        docs_dir=BASE_DIR / "docs",
        project_dir=project_dir,
        outputs_dir=outputs_dir,
        drafts_dir=outputs_dir / "drafts",
        reports_dir=outputs_dir / "reports",
        final_dir=outputs_dir / "final",
        media_dir=outputs_dir / "media",
        runs_dir=outputs_dir / "reports" / "runs",
        debug_prompts_dir=outputs_dir / "reports" / "debug_prompts",
        outline_chunks_dir=outputs_dir / "reports" / "outline_chunks",
        audiobook_dir=outputs_dir / "media" / "audiobook",
        art_dir=outputs_dir / "media" / "art",
        seed_path=_resolve_workspace_file(BASE_DIR, project_dir, "seed.txt"),
        voice_path=_resolve_workspace_file(BASE_DIR, project_dir, "voice.md"),
        world_path=_resolve_workspace_file(BASE_DIR, project_dir, "world.md"),
        characters_path=_resolve_workspace_file(BASE_DIR, project_dir, "characters.md"),
        canon_path=_resolve_workspace_file(BASE_DIR, project_dir, "canon.md"),
        outline_path=_resolve_workspace_file(BASE_DIR, project_dir, "outline.md"),
        manuscript_path=_resolve_workspace_file_in_dir(BASE_DIR, "outputs/final", "manuscript.md"),
        arc_summary_path=_resolve_workspace_file_in_dir(BASE_DIR, "outputs/reports", "arc_summary.md"),
        state_file=_resolve_workspace_file(BASE_DIR, project_dir, "state.json"),
        results_file=_resolve_workspace_file(BASE_DIR, project_dir, "results.tsv"),
        chapters_dir=_resolve_nested_output_dir(BASE_DIR, outputs_dir, "drafts", "chapters"),
        briefs_dir=_resolve_nested_output_dir(BASE_DIR, outputs_dir, "drafts", "briefs"),
        edit_logs_dir=_resolve_nested_output_dir(BASE_DIR, outputs_dir, "reports", "edit_logs"),
        eval_logs_dir=_resolve_nested_output_dir(BASE_DIR, outputs_dir, "reports", "eval_logs"),
        memory_dir=_resolve_nested_output_dir(BASE_DIR, outputs_dir, "reports", "memory"),
        anthropic_api_key=os.environ.get("ANTHROPIC_API_KEY", ""),
        anthropic_api_base_url=os.environ.get(
            "AUTONOVEL_API_BASE_URL", "https://api.anthropic.com"
        ),
        anthropic_beta=os.environ.get(
            "AUTONOVEL_ANTHROPIC_BETA", "context-1m-2025-08-07"
        ),
        writer_model=os.environ.get("AUTONOVEL_WRITER_MODEL", "claude-sonnet-4-6"),
        judge_model=os.environ.get("AUTONOVEL_JUDGE_MODEL", "claude-opus-4-6"),
        llm_timeout_seconds=int(os.environ.get("AUTONOVEL_LLM_TIMEOUT", "1800")),
        llm_max_retries=int(os.environ.get("AUTONOVEL_LLM_MAX_RETRIES", "3")),
        llm_retry_backoff_seconds=float(
            os.environ.get("AUTONOVEL_LLM_RETRY_BACKOFF", "2.0")
        ),
        debug_prompts_enabled=os.environ.get("AUTONOVEL_DEBUG_PROMPTS", "1").lower()
        not in {"0", "false", "no", "off"},
        fal_key=os.environ.get("FAL_KEY", ""),
        elevenlabs_api_key=os.environ.get("ELEVENLABS_API_KEY", ""),
    )
