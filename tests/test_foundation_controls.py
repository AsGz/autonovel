import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

from autonovel.pipeline import foundation


class FoundationControlTests(unittest.TestCase):
    def test_foundation_start_step_rejects_invalid_value(self):
        with redirect_stdout(StringIO()), self.assertRaises(ValueError):
            foundation.run_foundation({}, start_step=9, single_pass=True)

    def test_failed_step_exits_without_continuing(self):
        calls = []

        def fake_uv_run(command, timeout=1800):
            calls.append(command)
            class Result:
                returncode = 1
                stdout = ""
                stderr = "boom"
            return Result()

        with patch.object(foundation, "uv_run", side_effect=fake_uv_run):
            with redirect_stdout(StringIO()), self.assertRaises(RuntimeError):
                foundation.run_foundation({}, start_step=5, single_pass=True)

        self.assertEqual(calls, ["voice_fingerprint.py"])


if __name__ == "__main__":
    unittest.main()
