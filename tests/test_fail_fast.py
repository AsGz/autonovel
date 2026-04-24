import subprocess
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

from autonovel.pipeline import drafting, export, revision
from autonovel.pipeline.common import require_success


class FailFastTests(unittest.TestCase):
    def test_require_success_raises_on_nonzero_exit(self):
        result = subprocess.CompletedProcess("cmd", returncode=2, stdout="", stderr="bad")

        with self.assertRaises(RuntimeError):
            require_success(result, "example")

    def test_drafting_stops_when_draft_command_fails(self):
        state = {"chapters_total": 1, "chapters_drafted": 0}
        result = subprocess.CompletedProcess("draft", returncode=1, stdout="", stderr="bad")

        with patch.object(drafting, "uv_run", return_value=result):
            with redirect_stdout(StringIO()), self.assertRaises(RuntimeError):
                drafting.run_drafting(state, start_chapter=1, end_chapter=1)

    def test_revision_stops_when_adversarial_edit_fails(self):
        result = subprocess.CompletedProcess("adversarial", returncode=1, stdout="", stderr="bad")

        with patch.object(revision, "uv_run", return_value=result):
            with redirect_stdout(StringIO()), self.assertRaises(RuntimeError):
                revision.run_revision({"revision_cycle": 0}, max_cycles=1)

    def test_export_stops_when_build_outline_fails(self):
        result = subprocess.CompletedProcess("build_outline", returncode=1, stdout="", stderr="bad")

        with patch.object(export, "uv_run", return_value=result):
            with redirect_stdout(StringIO()), self.assertRaises(RuntimeError):
                export.run_export({})


if __name__ == "__main__":
    unittest.main()
