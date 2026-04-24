import unittest

from autonovel.seed_utils import extract_seed_title


class SeedUtilsTests(unittest.TestCase):
    def test_extracts_markdown_heading_title(self):
        self.assertEqual(extract_seed_title("# 废柴发明家的时光橡皮擦\n\n正文"), "废柴发明家的时光橡皮擦")

    def test_extracts_chinese_title_field(self):
        self.assertEqual(extract_seed_title("标题：博物馆的青铜小守卫"), "博物馆的青铜小守卫")

    def test_extracts_legacy_title_field(self):
        self.assertEqual(extract_seed_title("TITLE: The Bronze Guardian"), "The Bronze Guardian")


if __name__ == "__main__":
    unittest.main()
