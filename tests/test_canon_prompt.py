import unittest

from autonovel.prompts.foundation import build_canon_prompt


class CanonPromptTests(unittest.TestCase):
    def test_canon_prompt_locks_character_usage_boundaries(self):
        prompt = build_canon_prompt(
            seed="seed",
            world="world",
            characters="characters",
        )

        self.assertIn("人物使用边界", prompt)
        self.assertIn("主角团是苏苏、林小满、周一鸣", prompt)
        self.assertIn("不能要求每章都出现", prompt)
        self.assertIn("不得让小角色抢走主角团", prompt)

    def test_canon_prompt_prevents_over_inference_about_father_eraser(self):
        prompt = build_canon_prompt(
            seed="seed",
            world="world",
            characters="characters",
        )

        self.assertIn("因果边界与禁止推断", prompt)
        self.assertIn("爸爸寄过一盒旧零件", prompt)
        self.assertIn("不得推断爸爸知道南风文具修造社秘密", prompt)
        self.assertIn("未确认 / 不得自动推断", prompt)


if __name__ == "__main__":
    unittest.main()
