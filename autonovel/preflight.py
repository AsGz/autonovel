"""Preflight checks for local pipeline readiness."""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from pathlib import Path

from autonovel.config import get_settings
from autonovel.memory import (
    default_char_states,
    default_discovered_lore,
    default_story_summary,
)

SETTINGS = get_settings()


@dataclass
class CheckResult:
    name: str
    ok: bool
    message: str


def _exists(path: Path, label: str, *, required: bool = True) -> CheckResult:
    if path.exists():
        return CheckResult(label, True, str(path))
    level = "缺失" if required else "未生成"
    return CheckResult(label, not required, f"{level}: {path}")


def _json_file(path: Path, label: str, *, required: bool = True) -> CheckResult:
    if not path.exists():
        return CheckResult(label, not required, f"{'缺失' if required else '未生成'}: {path}")
    try:
        json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        return CheckResult(label, False, f"JSON 无法解析: {path} ({exc})")
    return CheckResult(label, True, str(path))


def run_preflight(*, phase: str | None = None, strict: bool = False) -> list[CheckResult]:
    """Return local readiness checks without calling external services."""
    checks: list[CheckResult] = [
        _exists(SETTINGS.project_dir, "project/ 目录"),
        _exists(SETTINGS.outputs_dir, "outputs/ 目录", required=False),
        _exists(SETTINGS.seed_path, "种子文件 project/seed.txt"),
        CheckResult(
            "ANTHROPIC_API_KEY",
            bool(SETTINGS.anthropic_api_key),
            "已配置" if SETTINGS.anthropic_api_key else "缺失: .env 中没有 ANTHROPIC_API_KEY",
        ),
        CheckResult(
            "uv 命令",
            shutil.which("uv") is not None,
            shutil.which("uv") or "未在 PATH 中找到 uv",
        ),
        CheckResult(
            "Python 包",
            True,
            "autonovel 包可导入",
        ),
    ]

    if phase in {None, "foundation", "drafting", "revision", "export"}:
        checks.extend(
            [
                _exists(SETTINGS.voice_path, "project/voice.md", required=phase not in {None, "foundation"}),
                _exists(SETTINGS.world_path, "project/world.md", required=phase not in {None, "foundation"}),
                _exists(SETTINGS.characters_path, "project/characters.md", required=phase not in {None, "foundation"}),
                _exists(SETTINGS.outline_path, "project/outline.md", required=phase not in {None, "foundation"}),
                _exists(SETTINGS.canon_path, "project/canon.md", required=phase not in {None, "foundation"}),
                _json_file(SETTINGS.state_file, "project/state.json", required=False),
            ]
        )

    if phase in {"drafting", "revision", "export"}:
        checks.extend(
            [
                _exists(SETTINGS.chapters_dir, "outputs/drafts/chapters/"),
                _exists(SETTINGS.memory_dir / "char_states.json", "memory/char_states.json", required=False),
                _exists(SETTINGS.memory_dir / "story_summary.json", "memory/story_summary.json", required=False),
                _exists(SETTINGS.memory_dir / "discovered_lore.json", "memory/discovered_lore.json", required=False),
            ]
        )

    if phase in {"revision", "export"}:
        checks.append(_exists(SETTINGS.arc_summary_path, "outputs/reports/arc_summary.md", required=False))

    if phase == "export":
        checks.append(_exists(SETTINGS.final_dir, "outputs/final/", required=False))

    if strict:
        for path, label, default in [
            (SETTINGS.memory_dir / "char_states.json", "memory/char_states.json", default_char_states()),
            (SETTINGS.memory_dir / "story_summary.json", "memory/story_summary.json", default_story_summary()),
            (SETTINGS.memory_dir / "discovered_lore.json", "memory/discovered_lore.json", default_discovered_lore()),
        ]:
            if path.exists() and path.stat().st_size == 0:
                checks.append(CheckResult(label, False, f"文件为空，期望默认结构: {default['schema_version']}"))

    return checks


def print_preflight(checks: list[CheckResult]) -> bool:
    """Print a concise report. Return True when all checks pass."""
    ok = True
    print("\nPRE-FLIGHT CHECK")
    print("=" * 60)
    for check in checks:
        marker = "OK" if check.ok else "FAIL"
        print(f"[{marker}] {check.name}: {check.message}")
        ok = ok and check.ok
    print("=" * 60)
    print("结果: 可以继续" if ok else "结果: 需要先处理 FAIL 项")
    return ok
