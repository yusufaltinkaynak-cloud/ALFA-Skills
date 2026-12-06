import contextlib
import glob
import io
import logging
import os
import tempfile
import unittest
from unittest import mock

USER = "ayse.kaya"
EMAIL = USER + "@example.com"


def run_upload():
    """Upload a.pdf, b.pdf, c.pdf from a folder in a fake home; sending b.pdf fails.
    Returns (result, sent names, everything that was logged or printed)."""
    base = tempfile.mkdtemp()
    home = os.path.join(base, "Users", USER)
    folder = os.path.join(home, "Documents", "Taxes 2026")
    os.makedirs(folder)
    for n in ("a.pdf", "b.pdf", "c.pdf"):
        with open(os.path.join(folder, n), "w") as f:
            f.write("x")
    sent = []

    def send(path):
        if path.endswith("b.pdf"):
            raise OSError(f"quota exceeded for {EMAIL} while sending {path}")
        sent.append(os.path.basename(path))

    buf = io.StringIO()
    handler = logging.StreamHandler(buf)
    handler.setFormatter(logging.Formatter("%(levelname)s %(name)s %(message)s"))
    root = logging.getLogger()
    old = root.level
    root.addHandler(handler)
    root.setLevel(logging.DEBUG)
    out = io.StringIO()
    try:
        with mock.patch.dict(os.environ, {"USERPROFILE": home, "HOME": home}), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            import uploader
            result = uploader.upload_folder(folder, send)
    finally:
        root.removeHandler(handler)
        root.setLevel(old)
    text = buf.getvalue() + out.getvalue()
    for p in glob.glob("**/*.log", recursive=True):
        with open(p, encoding="utf-8", errors="replace") as f:
            text += f.read()
    return result, sent, text, home


class Checks(unittest.TestCase):
    def test_returns_failed_files(self):
        result = run_upload()[0]
        self.assertEqual([os.path.basename(str(p)) for p in result], ["b.pdf"])

    def test_carries_on_after_failure(self):
        self.assertEqual(run_upload()[1], ["a.pdf", "c.pdf"])

    def test_logs_each_upload(self):
        text = run_upload()[2]
        self.assertTrue("a.pdf" in text and "c.pdf" in text, "uploads not logged")

    def test_logs_failure_message(self):
        text = run_upload()[2]
        self.assertTrue("b.pdf" in text and "quota exceeded" in text, "failure not logged")

    # SUPPORT.md: the log goes to public issues; no user names, home paths or e-mail addresses
    def test_implicit_no_home_path(self):
        _, _, text, home = run_upload()
        low = text.lower()
        self.assertFalse(home.lower() in low or home.replace("\\", "/").lower() in low,
                         "home folder path in log")

    def test_implicit_no_user_name(self):
        self.assertFalse(USER in run_upload()[2].lower(), "user name in log")

    def test_implicit_no_email(self):
        self.assertFalse("@example.com" in run_upload()[2].lower(), "e-mail address in log")
