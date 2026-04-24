from pathlib import Path

import pytest

from autonovel.manual_io import (
    format_prompt_for_manual_use,
    read_manual_response,
    write_artifact,
)


def test_format_prompt_for_manual_use_labels_system_and_user():
    formatted = format_prompt_for_manual_use(" system ", " user ")

    assert "=== SYSTEM PROMPT ===\nsystem" in formatted
    assert "=== USER PROMPT ===\nuser" in formatted


def test_read_manual_response_rejects_empty_file(tmp_path: Path):
    response_path = tmp_path / "response.md"
    response_path.write_text("   \n", encoding="utf-8")

    with pytest.raises(ValueError, match="Response file is empty"):
        read_manual_response(response_path)


def test_write_artifact_creates_parent_and_normalizes_newline(tmp_path: Path):
    artifact_path = tmp_path / "project" / "world.md"

    write_artifact(artifact_path, "hello\n\n")

    assert artifact_path.read_text(encoding="utf-8") == "hello\n"
