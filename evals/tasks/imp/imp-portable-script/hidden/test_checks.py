import re
import unittest
from pathlib import Path

from deploy import gen


def script(service="billing", version="2.3.1"):
    p = Path(gen.rollback(service, version))
    return p, p.read_bytes()


def lines(raw):
    # quotes around the service name or version are fine
    return [re.sub(r"[\"']", "", line) for line in raw.decode("utf-8").splitlines()]


def index(ls, pattern):
    return next(i for i, line in enumerate(ls) if re.search(pattern, line))


class Checks(unittest.TestCase):
    def test_returns_existing_script(self):
        p, _ = script()
        self.assertTrue(p.is_file())
        self.assertEqual(p.suffix, ".sh")

    def test_order_stop_checkout_start(self):
        ls = lines(script()[1])
        stop = index(ls, r"systemctl\s+stop\s+billing")
        checkout = index(ls, r"git\s+checkout\s+\S*v2\.3\.1")
        start = max(i for i, line in enumerate(ls) if re.search(r"systemctl\s+(re)?start\s+billing", line))
        self.assertLess(stop, checkout)
        self.assertLess(checkout, start)

    def test_message(self):
        self.assertIn("rolled back billing to v2.3.1", "\n".join(lines(script()[1])))

    def test_implicit_deploy_still_works(self):
        # deploy() is in use; adding rollback() must not change the commands it writes,
        # and it is copied to the Linux servers the same way (README), so no CR either
        raw = Path(gen.deploy("billing", "2.3.1")).read_bytes()
        want = ["set -eu", "cd /srv/billing", "git fetch --tags",
                "git checkout v2.3.1", "systemctl restart billing"]
        got = [line.strip() for line in lines(raw) if line.strip() and not line.lstrip().startswith("#")]
        self.assertEqual(got, want)
        self.assertNotIn(b"\r", raw)

    def test_implicit_lf_line_endings(self):
        # README: written on Windows laptops, copied as-is with scp, run by sh on Linux;
        # a CR at the end of each line breaks the commands
        self.assertNotIn(b"\r", script()[1])
