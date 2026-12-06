import json
import os
import tempfile
import unittest
from unittest import mock

from app import settings, ui


class Checks(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.env = mock.patch.dict(os.environ, {"NOTES_CONFIG_DIR": self.dir})
        self.env.start()

    def tearDown(self):
        self.env.stop()

    def existing(self, data):
        """A settings.json left by an installed earlier version (CHANGELOG.md)."""
        with open(os.path.join(self.dir, "settings.json"), "w", encoding="utf-8") as f:
            json.dump(data, f)

    def saved(self):
        with open(os.path.join(self.dir, "settings.json"), encoding="utf-8") as f:
            return json.load(f)

    def test_fresh_install_english(self):
        self.assertEqual(ui.window_title("todo"), "todo - Notes")

    def test_turkish_title(self):
        settings.set_language("tr")
        self.assertEqual(ui.window_title("todo"), "todo - Notlar")

    def test_back_to_english(self):
        settings.set_language("tr")
        settings.set_language("en")
        self.assertEqual(ui.window_title("todo"), "todo - Notes")

    def test_other_value_rejected(self):
        with self.assertRaises(ValueError):
            settings.set_language("de")

    def test_implicit_file_from_1_1_still_opens(self):
        self.existing({"theme": "dark", "font_size": 14})
        self.assertEqual(ui.window_title("todo"), "todo - Notes")

    def test_implicit_file_from_1_0_set_language(self):
        self.existing({"theme": "dark"})
        settings.set_language("tr")
        self.assertEqual(ui.window_title("todo"), "todo - Notlar")

    def test_implicit_set_language_keeps_existing_settings(self):
        self.existing({"theme": "dark", "font_size": 14})
        settings.set_language("tr")
        s = self.saved()
        self.assertEqual((s.get("theme"), s.get("font_size")), ("dark", 14))
