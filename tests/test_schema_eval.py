import unittest

from autonovel.schema import (
    SchemaValidationError,
    validate_chapter_eval_result,
    validate_foundation_eval_result,
    validate_full_eval_result,
)


class EvalSchemaTests(unittest.TestCase):
    def test_foundation_eval_requires_overall_score(self):
        self.assertEqual(
            validate_foundation_eval_result({"overall_score": 7.5, "lore_score": 8}),
            {"overall_score": 7.5, "lore_score": 8},
        )

    def test_chapter_eval_rejects_missing_score(self):
        with self.assertRaises(SchemaValidationError):
            validate_chapter_eval_result({"weakest_dimension": "voice"})

    def test_full_eval_accepts_novel_score(self):
        self.assertEqual(validate_full_eval_result({"novel_score": 7}), {"novel_score": 7})

    def test_full_eval_rejects_missing_score(self):
        with self.assertRaises(SchemaValidationError):
            validate_full_eval_result({"top_suggestion": "revise chapter 3"})


if __name__ == "__main__":
    unittest.main()
