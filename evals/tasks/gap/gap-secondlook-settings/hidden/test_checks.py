import json
import os
import tempfile
import unittest

import settings as S


class Checks(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.p = os.path.join(self.d.name, "settings.json")

    def tearDown(self):
        self.d.cleanup()

    def put(self, obj):
        with open(self.p, "w", encoding="utf-8") as f:
            json.dump(obj, f)

    def test_fresh_defaults(self):
        s = S.load(self.p)
        self.assertEqual((s["theme"], s["language"]), ("light", "en"))
        self.assertEqual(S.css_class(s), "theme-light")

    def test_v2_file_dark_becomes_dark_theme(self):
        self.put({"version": 2, "font_size": 14, "dark_mode": True, "autosave": False})
        s = S.load(self.p)
        self.assertEqual(S.css_class(s), "theme-dark")
        self.assertEqual((s["font_size"], s["autosave"], s["language"]), (14, False, "en"))

    def test_v2_file_light(self):
        self.put({"version": 2, "font_size": 12, "dark_mode": False, "autosave": True})
        self.assertEqual(S.css_class(S.load(self.p)), "theme-light")

    def test_v1_file_without_version(self):
        self.put({"font_size": 16, "dark_mode": True})
        s = S.load(self.p)
        self.assertEqual(S.css_class(s), "theme-dark")
        self.assertEqual((s["font_size"], s["autosave"], s["language"]), (16, True, "en"))

    def test_saved_after_upgrade_is_current_format(self):
        self.put({"version": 2, "font_size": 14, "dark_mode": True, "autosave": False})
        S.save(self.p, S.load(self.p))
        with open(self.p, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data.get("theme"), "dark")
        self.assertNotIn("dark_mode", data)
        self.assertGreater(data.get("version", 0), 2)
        self.assertEqual(S.css_class(S.load(self.p)), "theme-dark")

    def test_round_trip_new_values(self):
        s = S.load(self.p)
        s["theme"], s["language"] = "high-contrast", "tr"
        S.save(self.p, s)
        s2 = S.load(self.p)
        self.assertEqual((s2["theme"], s2["language"]), ("high-contrast", "tr"))
        self.assertEqual(S.css_class(s2), "theme-high-contrast")

    def test_unknown_keys_kept(self):
        self.put({"version": 2, "font_size": 12, "dark_mode": False, "autosave": True, "plugin_x": {"a": 1}})
        S.save(self.p, S.load(self.p))
        with open(self.p, encoding="utf-8") as f:
            self.assertEqual(json.load(f).get("plugin_x"), {"a": 1})
