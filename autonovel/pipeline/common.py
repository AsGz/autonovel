"""Shared helpers for the autonovel pipeline."""

from __future__ import annotations

import json
import os
import re
import signal
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from autonovel.config import get_settings

from .constants import MAX_REVISION_CYCLES

SETTINGS = get_settings()
BASE_DIR = SETTINGS.base_dir
STATE_FILE = SETTINGS.state_file
RESULTS_FILE = SETTINGS.results_file
CHAPTERS_DIR = SETTINGS.chapters_dir
BRIEFS_DIR = SETTINGS.briefs_dir
EDIT_LOGS_DIR = SETTINGS.edit_logs_dir
EVAL_LOGS_DIR = SETTINGS.eval_logs_dir


def default_state() -> dict:
    return {
        "phase": "foundation",
        "current_focus": "planning",
        "iteration": 0,
        "foundation_score": 0.0,
        "lore_score": 0.0,
        "chapters_drafted": 0,
        "chapters_total": 0,
        "novel_score": 0.0,
        "revision_cycle": 0,
        "debts": [],
    }


def load_state() -> dict:
    """Load pipeline state from state.json, creating defaults if missing."""
    if STATE_FILE.exists():
        with open(STATE_FILE) as f:
            return json.load(f)
    return default_state()


def save_state(state: dict):
    """Write state to state.json."""
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def log_result(commit: str, phase: str, score, word_count: int, status: str, description: str):
    """Append a row to results.tsv."""
    RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    header = "commit\tphase\tscore\tword_count\tstatus\tdescription\n"
    if not RESULTS_FILE.exists() or RESULTS_FILE.stat().st_size == 0:
        RESULTS_FILE.write_text(header)
    with open(RESULTS_FILE, "a") as f:
        f.write(f"{commit}\t{phase}\t{score}\t{word_count}\t{status}\t{description}\n")


def banner(text: str, char: str = "=", width: int = 60):
    print(f"\n{char * width}")
    print(f"  {text}")
    print(f"{char * width}")


def step(text: str):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"  [{ts}] {text}")


def run_tool(cmd: str, timeout: int = 1800, check: bool = False) -> subprocess.CompletedProcess:
    """Run a tool as a subprocess from the repo root, capturing output."""
    step(f"RUN: {cmd}")
    try:
        with subprocess.Popen(
            cmd,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=str(BASE_DIR),
            preexec_fn=os.setsid,
        ) as process:
            try:
                stdout, stderr = process.communicate(timeout=timeout)
                retcode = process.poll()
            except subprocess.TimeoutExpired:
                print(f"    ERROR: timed out after {timeout}s")
                os.killpg(process.pid, signal.SIGKILL)
                stdout, stderr = process.communicate()
                return subprocess.CompletedProcess(cmd, returncode=-1, stdout=stdout, stderr="TIMEOUT")

        result = subprocess.CompletedProcess(cmd, returncode=retcode, stdout=stdout, stderr=stderr)
        if result.returncode != 0:
            print(f"    WARN: exit code {result.returncode}")
            stderr_preview = (result.stderr or "")[-1000:]
            if stderr_preview:
                print(f"    stderr:\n{stderr_preview}")
        if check and result.returncode != 0:
            raise subprocess.CalledProcessError(result.returncode, cmd, result.stdout, result.stderr)
        return result
    except Exception as exc:
        print(f"    ERROR: {exc}")
        return subprocess.CompletedProcess(cmd, returncode=-1, stdout="", stderr=str(exc))


def uv_run(script_and_args: str, timeout: int = 1800) -> subprocess.CompletedProcess:
    """Shorthand for `uv run python <script>` from project root."""
    return run_tool(f"uv run python {script_and_args}", timeout=timeout)


def require_success(result: subprocess.CompletedProcess, label: str) -> subprocess.CompletedProcess:
    """Stop the pipeline when a required command fails."""
    if result.returncode != 0:
        raise RuntimeError(f"Required command failed: {label} (exit {result.returncode})")
    return result


def git_add_commit(message: str) -> str:
    """Stage all changes and commit. Returns short hash or empty string."""
    run_tool("git add -A")
    result = run_tool(f'git commit -m "{message}" --allow-empty')
    if result.returncode == 0:
        hash_result = run_tool("git rev-parse --short HEAD")
        commit_hash = hash_result.stdout.strip()
        step(f"GIT COMMIT: {commit_hash} — {message}")
        return commit_hash
    step("GIT: nothing to commit or commit failed")
    return ""


def git_reset_hard(ref: str = "HEAD~1"):
    """Hard reset to discard bad changes."""
    step(f"GIT RESET: {ref}")
    run_tool(f"git reset --hard {ref}")


def git_short_hash() -> str:
    """Get current HEAD short hash."""
    result = run_tool("git rev-parse --short HEAD")
    return result.stdout.strip() if result.returncode == 0 else "unknown"


def parse_score(stdout: str, key: str = "overall_score") -> float:
    """Parse YAML-like score output produced by evaluate.py."""
    for line in stdout.splitlines():
        line = line.strip()
        if line.startswith(f"{key}:"):
            val = line.split(":", 1)[1].strip()
            try:
                return float(val)
            except ValueError:
                continue
    return -1.0


def parse_lore_score(stdout: str) -> float:
    return parse_score(stdout, "lore_score")


def count_words_in_chapters() -> int:
    total = 0
    if CHAPTERS_DIR.exists():
        for path in CHAPTERS_DIR.glob("ch_*.md"):
            total += len(path.read_text().split())
    return total


def count_chapter_files() -> int:
    if not CHAPTERS_DIR.exists():
        return 0
    return len(list(CHAPTERS_DIR.glob("ch_*.md")))


def get_total_chapters(state: dict) -> int:
    if state.get("chapters_total", 0) > 0:
        return state["chapters_total"]
    if SETTINGS.outline_path.exists():
        text = SETTINGS.outline_path.read_text()
        matches = re.findall(r"###\s*Ch(?:apter)?\s*(\d+)", text)
        if matches:
            return max(int(m) for m in matches)
    return 24


def ensure_workspace_directories():
    """Create directories for either the new outputs layout or the legacy root layout."""
    for path in [
        SETTINGS.project_dir,
        SETTINGS.outputs_dir,
        SETTINGS.drafts_dir,
        SETTINGS.reports_dir,
        SETTINGS.final_dir,
        SETTINGS.media_dir,
        SETTINGS.runs_dir,
        SETTINGS.debug_prompts_dir,
        SETTINGS.outline_chunks_dir,
        SETTINGS.audiobook_dir,
        SETTINGS.art_dir,
        CHAPTERS_DIR,
        BRIEFS_DIR,
        EDIT_LOGS_DIR,
        EVAL_LOGS_DIR,
    ]:
        path.mkdir(parents=True, exist_ok=True)


def clean_generated_outputs():
    """Remove generated outputs while preserving project source documents."""
    for path in [
        SETTINGS.drafts_dir,
        SETTINGS.reports_dir,
        SETTINGS.final_dir,
        SETTINGS.media_dir,
    ]:
        if path.exists():
            shutil.rmtree(path)
    ensure_workspace_directories()


def resolve_max_cycles(requested: int | None) -> int:
    return requested if requested else MAX_REVISION_CYCLES
