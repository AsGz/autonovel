import unittest
from contextlib import redirect_stdout
from io import StringIO

from autonovel.preflight import CheckResult, print_preflight, run_preflight


class PreflightTests(unittest.TestCase):
    def test_run_preflight_returns_named_checks(self):
        checks = run_preflight(phase="foundation")

        self.assertTrue(checks)
        self.assertTrue(any(check.name == "种子文件 project/seed.txt" for check in checks))

    def test_print_preflight_returns_false_for_failures(self):
        checks = [CheckResult("example", False, "missing")]

        with redirect_stdout(StringIO()):
            self.assertFalse(print_preflight(checks))


if __name__ == "__main__":
    unittest.main()
