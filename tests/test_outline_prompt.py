import unittest

from autonovel.prompts.foundation import build_outline_chunk_prompt, build_outline_map_prompt


class OutlinePromptTests(unittest.TestCase):
    def test_outline_map_prompt_defers_climax(self):
        prompt = build_outline_map_prompt(
            seed="seed",
            mystery="mystery",
            world="world",
            characters="characters",
            total_chapters=24,
        )

        self.assertIn("全书节奏骨架", prompt)
        self.assertIn("第 20-22 章", prompt)
        self.assertIn("第 1-12 章不能完成最终对抗", prompt)

    def test_chunk_prompt_includes_outline_map_guardrails(self):
        prompt = build_outline_chunk_prompt(
            seed="seed",
            mystery="mystery",
            world="world",
            characters="characters",
            voice_part2="voice",
            craft="craft",
            total_chapters=24,
            chunk_start=1,
            chunk_end=12,
            previous_chunks="",
            chunk_index=1,
            chunk_count=2,
            outline_map="第1章：开端",
        )

        self.assertIn("全书节奏骨架", prompt)
        self.assertIn("不得解决核心反派", prompt)
        self.assertIn("不要把后面章节的高潮", prompt)


if __name__ == "__main__":
    unittest.main()
