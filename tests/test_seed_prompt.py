import unittest

from autonovel.prompts import build_seed_prompt


class SeedPromptTests(unittest.TestCase):
    def test_seed_prompt_includes_count_and_theme(self):
        prompt = build_seed_prompt(count=3, theme="山海经都市奇幻")

        self.assertIn("请生成 3 个", prompt)
        self.assertIn("山海经都市奇幻", prompt)

    def test_riff_prompt_uses_requested_count(self):
        prompt = build_seed_prompt(count=2, idea="魔法会消耗记忆", theme="儿童文学")

        self.assertIn("生成 2 个变体", prompt)
        self.assertIn("魔法会消耗记忆", prompt)
        self.assertIn("儿童文学", prompt)


if __name__ == "__main__":
    unittest.main()
