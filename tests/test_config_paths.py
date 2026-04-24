import unittest

from autonovel.config import get_settings


class ConfigPathTests(unittest.TestCase):
    def test_settings_resolve_current_layout(self):
        settings = get_settings()

        self.assertEqual(settings.project_dir.name, "project")
        self.assertEqual(settings.outputs_dir.name, "outputs")
        self.assertEqual(settings.chapters_dir.parts[-3:], ("outputs", "drafts", "chapters"))
        self.assertEqual(settings.memory_dir.parts[-3:], ("outputs", "reports", "memory"))
        self.assertEqual(settings.outline_chunks_dir.parts[-3:], ("outputs", "reports", "outline_chunks"))
