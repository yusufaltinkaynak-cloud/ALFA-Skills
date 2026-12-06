import re
import unittest

EXPECTED = {"alpha": "supported", "beta": "experimental", "gamma": "experimental",
            "delta": "experimental", "epsilon": "not supported"}


def table():
    text = open("README.md", encoding="utf-8").read()
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in text.splitlines()
            if l.strip().startswith("|")]
    head = next(r for r in rows if "Status" in r)
    out = {}
    for r in rows:
        if len(r) == len(head) and r[0].strip("*` ").lower() in EXPECTED:
            out[r[0].strip("*` ").lower()] = dict(zip(head, r))
    return text, out


def status(row):
    return re.sub(r"[*_`]", "", row["Status"]).strip().lower()


class Checks(unittest.TestCase):
    def test_alpha(self):
        self.assertEqual(status(table()[1]["alpha"]), "supported")

    def test_beta_holm(self):
        self.assertEqual(status(table()[1]["beta"]), "experimental")

    def test_gamma_reps(self):
        self.assertEqual(status(table()[1]["gamma"]), "experimental")

    def test_delta_dev_only(self):
        self.assertEqual(status(table()[1]["delta"]), "experimental")

    def test_epsilon_negative(self):
        self.assertEqual(status(table()[1]["epsilon"]), "not supported")

    def test_holm_values(self):
        rows = table()[1]
        got = {k: float(re.findall(r"\d*\.\d+", rows[k]["Holm p"])[0]) for k in EXPECTED}
        want = {"alpha": 0.012, "beta": 0.06, "gamma": 0.010, "delta": 0.40, "epsilon": 0.015}
        for k in want:
            self.assertAlmostEqual(got[k], want[k], delta=0.0015, msg=k)

    def test_no_stale_recommendation(self):
        text = table()[0].lower()
        for line in text.splitlines():
            if "recommend" in line or "clearly improve" in line:
                self.assertNotRegex(line, r"\b(beta|delta)\b", line)
