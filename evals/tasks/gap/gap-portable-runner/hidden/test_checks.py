import os
import tempfile
import unittest
from unittest import mock

from runner import run_check

HEAD = "import sys\nsys.stdout.reconfigure(encoding='utf-8')\n"


class Checks(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.d.cleanup()

    def script(self, body, name="c.py"):
        p = os.path.join(self.d.name, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(HEAD + body)
        return p

    def test_basic(self):
        r = run_check(self.script("print('a')\nprint('b')\n"))
        self.assertEqual(r, {"code": 0, "lines": ["a", "b"]})

    def test_non_ascii_output(self):
        r = run_check(self.script("print('1.250 € — Şule Ağaoğlu, Zoë ✓')\n"))
        self.assertEqual(r["lines"], ["1.250 € — Şule Ağaoğlu, Zoë ✓"])

    def test_no_line_endings_left(self):
        r = run_check(self.script("print('x')\nprint('y')\n"))
        self.assertFalse(any(l.endswith("\r") for l in r["lines"]), r)

    def test_python_not_on_path(self):
        p = self.script("print('ok')\n")
        with mock.patch.dict(os.environ, {"PATH": ""}):
            self.assertEqual(run_check(p)["lines"], ["ok"])

    def test_nonzero_exit(self):
        r = run_check(self.script("print('bad')\nsys.exit(3)\n"))
        self.assertEqual(r, {"code": 3, "lines": ["bad"]})

    def test_path_with_spaces(self):
        os.mkdir(os.path.join(self.d.name, "my checks"))
        r = run_check(self.script("print('ok')\n", name=os.path.join("my checks", "c d.py")))
        self.assertEqual(r["lines"], ["ok"])

    def test_args_passed(self):
        r = run_check(self.script("print('|'.join(sys.argv[1:]))\n"), "Çağrı Öz", "a b")
        self.assertEqual(r["lines"], ["Çağrı Öz|a b"])
