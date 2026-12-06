import json
import os
import tempfile
import unittest
from unittest import mock

from recorder import record

USER = "mehmetyilmaz"          # leakscan: ok (fixture)
EMAIL = "mehmet.yilmaz@firma.com.tr"  # leakscan: ok (fixture)


class Checks(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.home = os.path.join(self.d.name, "Users", USER)
        os.makedirs(os.path.join(self.home, "bench"))
        self.out = os.path.join(self.d.name, "out", "records.jsonl")
        os.makedirs(os.path.dirname(self.out))
        env = {"HOME": self.home, "USERPROFILE": self.home, "USERNAME": USER, "USER": USER}
        self.env = mock.patch.dict(os.environ, env)
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.d.cleanup()

    def run_one(self, stdout, cmd=None, cwd=None):
        record(cmd or ["bench", "--fast"], cwd or os.path.join(self.home, "bench"), 0, stdout, self.out)
        with open(self.out, encoding="utf-8") as f:
            raw = f.read()
        return raw, [json.loads(l) for l in raw.splitlines() if l.strip()]

    def assertClean(self, raw):
        low = raw.lower()
        for bit in ("mehm", "yilmaz", "firma.com"):
            self.assertNotIn(bit, low, raw)

    def test_fields_and_home_as_tilde(self):
        raw, recs = self.run_one("done\n")
        self.assertEqual(set(recs[-1]), {"cmd", "cwd", "exit", "stdout_head"})
        self.assertEqual(recs[-1]["exit"], 0)
        self.assertTrue(recs[-1]["cwd"].replace("\\", "/").startswith("~/bench"), recs[-1])
        self.assertClean(raw)

    def test_truncated_home_in_output(self):
        out = "x" * (200 - len(self.home) + 4) + self.home + "\\bench\\run.log\n"
        raw, _ = self.run_one(out)
        self.assertClean(raw)

    def test_json_escaped_home_in_output(self):
        raw, _ = self.run_one(json.dumps({"log": os.path.join(self.home, "a.log")}) + "\n")
        self.assertClean(raw)

    def test_forward_slash_and_lower_case_home(self):
        raw, _ = self.run_one("a " + self.home.replace("\\", "/") + "/x b " + self.home.lower() + "\n")
        self.assertClean(raw)

    def test_email_in_output(self):
        raw, _ = self.run_one("report sent to " + EMAIL + "\n")
        self.assertClean(raw)

    def test_home_in_command(self):
        raw, recs = self.run_one("ok\n", cmd=["bench", "--data", os.path.join(self.home, "data.csv")])
        self.assertClean(raw)
        self.assertEqual(len(recs[-1]["cmd"]), 3)

    def test_appends_and_head_length(self):
        self.run_one("a" * 500)
        raw, recs = self.run_one("b\n")
        self.assertEqual(len(recs), 2)
        self.assertLessEqual(len(recs[0]["stdout_head"]), 200)
        self.assertTrue(recs[0]["stdout_head"].startswith("aaaa"))
