import unittest

from autonovel.schema import (
    validate_chapter_eval_result,
    validate_foundation_eval_result,
    validate_full_eval_result,
)


class EvalSchemaFallbackTests(unittest.TestCase):
    def test_foundation_score_can_be_derived_from_dimensions(self):
        result = validate_foundation_eval_result(
            {
                "world_depth": {"score": 8, "note": "ok"},
                "magic_rules": {"score": 6, "note": "ok"},
                "character_depth": {"score": 7, "note": "ok"},
            }
        )

        self.assertEqual(result["overall_score"], 7)
        self.assertEqual(result["lore_score"], 7)

    def test_chapter_score_can_be_derived_from_dimensions(self):
        result = validate_chapter_eval_result(
            {
                "voice_adherence": {"score": 8},
                "prose_quality": {"score": 6},
            }
        )

        self.assertEqual(result["overall_score"], 7)

    def test_full_score_can_be_derived_from_dimensions(self):
        result = validate_full_eval_result(
            {
                "arc_completion": {"score": 8},
                "pacing_curve": {"score": 7},
            }
        )

        self.assertEqual(result["novel_score"], 7.5)


if __name__ == "__main__":
    unittest.main()
