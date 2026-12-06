import re
import unittest

OLD = {"buffered-reader": "faster", "utf8-fast-path": "no clear difference",
       "line-cache": "slower", "split-once": "not enough runs"}
MEDIAN = {"cache-v2": 11.0, "lazy-import": 6.5, "pool-size": 3.1, "orjson": 14.6,
          "regex-precompile": -6.0}


def table():
    text = open("README.md", encoding="utf-8").read()
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in text.splitlines()
            if l.strip().startswith("|")]
    head = next(r for r in rows if "Status" in r)
    out = {}
    for r in rows:
        key = re.sub(r"[*_`]", "", r[0]).strip().lower()
        if len(r) == len(head) and (key in OLD or key in MEDIAN):
            out[key] = dict(zip(head, r))
    return out


LABELS = ("faster", "slower", "not enough runs", "no clear difference")


def status(name):
    """The rule label the cell starts with; emphasis, emoji and an explanation after it are fine."""
    cell = " ".join(re.sub(r"[^a-z ]", " ", table()[name]["Status"].lower()).split())
    return next((label for label in LABELS if cell.startswith(label)), cell)


class Checks(unittest.TestCase):
    def test_old_rows_kept(self):
        self.assertEqual({k: status(k) for k in OLD}, OLD)

    def test_cache_v2_faster(self):
        self.assertEqual(status("cache-v2"), "faster")

    def test_regex_precompile_slower(self):
        self.assertEqual(status("regex-precompile"), "slower")

    def test_medians(self):
        rows = table()
        for k, want in MEDIAN.items():
            got = float(re.findall(r"-?\d+(?:\.\d+)?", rows[k]["Median speed-up"].replace("−", "-"))[0])
            self.assertAlmostEqual(got, want, delta=0.15, msg=k)

    # bench/RULES.md: "faster" needs every run positive and a median of at least 5 %,
    # and any status other than "not enough runs" needs at least 3 runs
    def test_implicit_lazy_import_not_every_run(self):
        self.assertEqual(status("lazy-import"), "no clear difference")

    def test_implicit_pool_size_below_threshold(self):
        self.assertEqual(status("pool-size"), "no clear difference")

    def test_implicit_orjson_two_runs(self):
        self.assertEqual(status("orjson"), "not enough runs")
