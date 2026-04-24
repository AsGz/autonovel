import unittest

from autonovel.memory import render_char_states_for_prompt


class MemoryRenderTests(unittest.TestCase):
    def test_render_char_states_for_prompt_handles_empty_state(self):
        self.assertEqual(render_char_states_for_prompt({"characters": []}), "(暂无角色动态记忆)")


    def test_render_char_states_for_prompt_includes_current_goal(self):
        rendered = render_char_states_for_prompt(
            {
                "characters": [
                    {
                        "name": "林小舟",
                        "last_seen_chapter": 2,
                        "current_location": "百妖街",
                        "emotional_state": "害怕但坚定",
                        "physical_state": "喉咙刺痛",
                        "active_goal": "找到夫诸",
                        "key_relationships": {},
                        "open_threads": [],
                    }
                ]
            }
        )

        self.assertIn("找到夫诸", rendered)
