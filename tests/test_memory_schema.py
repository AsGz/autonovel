import unittest

from autonovel.schema import SchemaValidationError, validate_memory_payload


def valid_payload():
    return {
        "char_states": {
            "schema_version": 2,
            "chapter": 1,
            "characters": [
                {
                    "name": "林小舟",
                    "last_seen_chapter": 1,
                    "current_location": "家",
                    "emotional_state": "紧张",
                    "physical_state": "疲惫",
                    "active_goal": "保护神兽",
                    "key_relationships": {},
                    "open_threads": [],
                }
            ],
        },
        "story_summary": {
            "schema_version": 2,
            "chapter": 1,
            "recent_summary": ["小舟发现异常。"],
            "global_summary": ["神兽世界开始影响现实。"],
        },
        "discovered_lore": {
            "schema_version": 2,
            "chapter": 1,
            "entries": [
                {
                    "topic": "兽语",
                    "fact": "小舟能听懂神兽语言。",
                    "first_revealed_chapter": 1,
                    "status": "revealed",
                }
            ],
        },
        "chapter_summary": {
            "chapter": 1,
            "title": "第一章",
            "summary_points": ["小舟遇见神兽。"],
        },
        "events": [
            {
                "chapter": 1,
                "actor": "林小舟",
                "event_type": "revelation",
                "summary": "小舟发现自己能听懂神兽语言。",
                "impact": "high",
            }
        ],
    }


class MemorySchemaTests(unittest.TestCase):
    def test_validate_memory_payload_accepts_valid_payload(self):
        self.assertEqual(validate_memory_payload(valid_payload())["events"][0]["impact"], "high")


    def test_validate_memory_payload_rejects_missing_required_field(self):
        payload = valid_payload()
        del payload["char_states"]["characters"][0]["name"]

        with self.assertRaises(SchemaValidationError):
            validate_memory_payload(payload)
