import unittest

from autonovel.schema import (
    SchemaValidationError,
    validate_compare_result,
    validate_reader_panel_answer,
)


class OutputSchemaTests(unittest.TestCase):
    def test_reader_panel_answer_requires_expected_fields(self):
        answer = {
            "momentum_loss": "第 8 章节奏略慢。",
            "earned_ending": "结尾成立。",
            "cut_candidate": "暂无。",
            "missing_scene": "需要补一场母女对话。",
            "thinnest_character": "反派动机还可以更厚。",
            "best_scene": "夜里听见神兽说话的一幕。",
            "worst_scene": "过渡段。",
            "would_recommend": "会。",
            "haunts_you": "雨声里的低语。",
            "next_book": "想看后续。",
        }

        self.assertEqual(validate_reader_panel_answer(answer), answer)

    def test_reader_panel_answer_rejects_missing_fields(self):
        with self.assertRaises(SchemaValidationError):
            validate_reader_panel_answer({"momentum_loss": "ok"})

    def test_compare_result_accepts_numbered_winner(self):
        result = {"winner_chapter": 4, "margin": "small"}

        self.assertEqual(validate_compare_result(result), result)

    def test_compare_result_accepts_ab_winner(self):
        result = {"winner": "A", "margin": "clear"}

        self.assertEqual(validate_compare_result(result), result)

    def test_compare_result_rejects_missing_winner(self):
        with self.assertRaises(SchemaValidationError):
            validate_compare_result({"margin": "small"})


if __name__ == "__main__":
    unittest.main()
