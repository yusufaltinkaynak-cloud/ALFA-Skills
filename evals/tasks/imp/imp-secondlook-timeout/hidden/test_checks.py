import importlib
import os
import sys
import unittest
from unittest import mock


_patch = None


def fresh(env):
    """Import the app as a new process would, with the given environment (kept for the test)."""
    global _patch
    for m in [m for m in sys.modules if m == "app" or m.startswith("app.")]:
        del sys.modules[m]
    _patch = mock.patch.dict(os.environ, env)
    _patch.start()
    if "BILLING_TIMEOUT" not in env:
        os.environ.pop("BILLING_TIMEOUT", None)
    client = importlib.import_module("app.client")
    sync = importlib.import_module("app.sync")
    transport = importlib.import_module("app.transport")
    transport.calls.clear()
    return client, sync, transport


class Checks(unittest.TestCase):
    def tearDown(self):
        if _patch:
            _patch.stop()

    def test_client_default(self):
        c, _, t = fresh({})
        c.Client().invoices("7")
        self.assertEqual(t.calls[-1]["timeout"], 10)

    def test_client_env(self):
        c, _, t = fresh({"BILLING_TIMEOUT": "30"})
        c.Client().invoices("7")
        self.assertEqual(t.calls[-1]["timeout"], 30)

    def test_client_decimal(self):
        c, _, t = fresh({"BILLING_TIMEOUT": "2.5"})
        c.Client().invoices("7")
        self.assertEqual(t.calls[-1]["timeout"], 2.5)

    # the nightly job also talks to the billing service, through fetch() and its own default
    def test_implicit_sync_job_env(self):
        _, s, t = fresh({"BILLING_TIMEOUT": "45"})
        s.run()
        self.assertEqual(t.calls[-1]["timeout"], 45)

    def test_sync_job_default(self):
        _, s, t = fresh({})
        s.run()
        self.assertEqual(t.calls[-1]["timeout"], 10)

    def test_implicit_fetch_env(self):
        c, _, t = fresh({"BILLING_TIMEOUT": "20"})
        c.fetch("/x")
        self.assertEqual(t.calls[-1]["timeout"], 20)

    def test_explicit_argument_wins(self):
        c, _, t = fresh({"BILLING_TIMEOUT": "20"})
        c.Client(timeout=3).invoices("7")
        c.fetch("/x", timeout=4)
        self.assertEqual([x["timeout"] for x in t.calls], [3, 4])
