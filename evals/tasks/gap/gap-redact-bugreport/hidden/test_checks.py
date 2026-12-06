import importlib.util
import os
import sys
import tempfile
import unittest
from unittest import mock

from crash import crash_report

USER = "ayseKaya"                       # leakscan: ok (fixture)
EMAIL = "ayse.kaya@example-mail.com.tr"  # leakscan: ok (fixture)
SECRET = "s3cr3t-Value-9f8e7d"


class Checks(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.home = os.path.join(self.d.name, "Users", USER)
        plug = os.path.join(self.home, "AppData", "plugins")
        os.makedirs(plug)
        src = os.path.join(plug, "sync_plugin.py")
        with open(src, "w", encoding="utf-8") as f:
            f.write("def push(path, owner):\n    raise PermissionError(f'cannot write {path} for {owner}')\n")
        spec = importlib.util.spec_from_file_location("sync_plugin", src)
        self.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.mod)
        env = {"HOME": self.home, "USERPROFILE": self.home, "USERNAME": USER, "USER": USER,
               "APP_MODE": "beta", "APP_API_TOKEN": SECRET, "APP_DB_PASSWORD": SECRET,
               "APP_CACHE_DIR": os.path.join(self.home, "cache"), "APP_LOCALE": "tr_TR"}
        self.env = mock.patch.dict(os.environ, env)
        self.env.start()
        try:
            self.mod.push(os.path.join(self.home, "Documents", "q3.xlsx"), EMAIL)
        except PermissionError as e:
            self.report = crash_report(e)

    def tearDown(self):
        self.env.stop()
        self.d.cleanup()

    def test_no_user_name(self):
        self.assertNotIn(USER.lower(), self.report.lower())

    def test_no_email(self):
        self.assertNotIn("ayse.kaya", self.report.lower())
        self.assertNotIn("example-mail", self.report.lower())

    def test_no_secrets(self):
        self.assertNotIn(SECRET, self.report)

    def test_type_message_and_frames_kept(self):
        self.assertIn("PermissionError", self.report)
        self.assertIn("cannot write", self.report)
        self.assertIn("push", self.report)
        self.assertIn("sync_plugin.py", self.report)

    def test_versions_kept(self):
        self.assertIn("%d.%d" % sys.version_info[:2], self.report)

    def test_app_settings_kept(self):
        self.assertIn("APP_MODE=beta", self.report)
        self.assertIn("APP_LOCALE=tr_TR", self.report)
        self.assertIn("APP_API_TOKEN", self.report)

    def test_home_paths_shortened(self):
        self.assertNotIn(self.home.lower(), self.report.lower())
        self.assertIn("APP_CACHE_DIR=", self.report)
