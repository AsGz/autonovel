import unittest

from outline_check import check_outline_text, extract_chapter_numbers


class OutlineCheckTests(unittest.TestCase):
    def test_extract_chapter_numbers_supports_english_and_chinese_headings(self):
        text = "### Ch 1: Start\n\n### 第 2 章：继续\n"

        self.assertEqual(extract_chapter_numbers(text), [1, 2])


    def test_outline_check_reports_missing_chapter(self):
        text = "### Ch 1: Start\n\n### Ch 3: Later\n\n## Foreshadowing Ledger\n"

        issues = check_outline_text(text, expected_total=3)

        self.assertTrue(any("缺少章节" in issue for issue in issues))


    def test_outline_check_accepts_continuous_outline_with_ledger(self):
        text = "### Ch 1: Start\n\n### Ch 2: Continue\n\n## Foreshadowing Ledger\n"

        self.assertEqual(check_outline_text(text, expected_total=2), [])
