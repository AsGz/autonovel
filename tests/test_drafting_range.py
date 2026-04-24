import unittest
from contextlib import redirect_stdout
from io import StringIO

from autonovel.pipeline.drafting import run_drafting


class DraftingRangeTests(unittest.TestCase):
    def test_rejects_invalid_range_order(self):
        state = {"chapters_total": 24, "chapters_drafted": 0}

        with redirect_stdout(StringIO()), self.assertRaises(ValueError):
            run_drafting(state, start_chapter=5, end_chapter=4)

    def test_rejects_range_beyond_total(self):
        state = {"chapters_total": 3, "chapters_drafted": 0}

        with redirect_stdout(StringIO()), self.assertRaises(ValueError):
            run_drafting(state, start_chapter=1, end_chapter=4)


if __name__ == "__main__":
    unittest.main()
