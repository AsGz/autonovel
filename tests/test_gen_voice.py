import unittest

from gen_voice import split_voice_part1
from autonovel.prompts.foundation import build_voice_prompt


class GenVoiceTests(unittest.TestCase):
    def test_split_voice_part1_preserves_guardrails(self):
        text = "# Voice\n\n## Part 1: Guardrails\nA\n\n## Part 2: Voice Identity\nB"

        self.assertEqual(split_voice_part1(text), "# Voice\n\n## Part 1: Guardrails\nA\n\n")

    def test_build_voice_prompt_requests_chinese_part2(self):
        prompt = build_voice_prompt(seed="# 时光橡皮擦")

        self.assertIn("## Part 2: Voice Identity", prompt)
        self.assertIn("全部使用简体中文", prompt)
        self.assertIn("苏苏", prompt)


if __name__ == "__main__":
    unittest.main()
