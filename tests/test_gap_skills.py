"""Tests for the gap-targeted skills: portcheck, claimcheck, leakscan."""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PORT = ROOT / "skills/alfa-portable/scripts/portcheck.py"
CLAIM = ROOT / "skills/alfa-claims/scripts/claimcheck.py"
LEAK = ROOT / "skills/alfa-redact/scripts/leakscan.py"


def run(script, *args, cwd=None):
    return subprocess.run([sys.executable, str(script), *map(str, args)], capture_output=True,
                          text=True, encoding="utf-8", errors="replace", cwd=cwd)


@pytest.fixture
def tmp():
    with tempfile.TemporaryDirectory() as d:
        yield Path(d)


# ---------- portcheck ----------

BAD_PY = '''import subprocess, sys
from pathlib import Path

def rewrite(p):
    lines = open(p).read().splitlines()
    Path(p).write_text("\\n".join(lines))
    subprocess.run(["python", "x.py"], text=True)
    return Path(p).read_text()
'''

GOOD_PY = '''import subprocess, sys
from pathlib import Path

def rewrite(p):
    data = open(p, "rb").read()
    with open(p, "w", encoding="utf-8", newline="") as fh:
        fh.write(data.decode("utf-8"))
    subprocess.run([sys.executable, "x.py"], text=True, encoding="utf-8")
    subprocess.run(["python", "x.py"])  # portcheck: ok  (documented example)
    return Path(p).read_text(encoding="utf-8")
'''


def test_portcheck_flags_each_rule(tmp):
    (tmp / "bad.py").write_text(BAD_PY, encoding="utf-8")
    r = run(PORT, tmp / "bad.py")
    assert r.returncode == 1, r.stdout
    for code in ("P1", "P2", "P3", "P4", "P5"):
        assert f" {code} " in r.stdout, (code, r.stdout)


def test_portcheck_clean_code_and_suppression(tmp):
    (tmp / "good.py").write_text(GOOD_PY, encoding="utf-8")
    r = run(PORT, tmp)
    assert r.returncode == 0, r.stdout
    assert "0 finding(s)" in r.stdout


ALIASED_PY = '''import io, codecs
import subprocess as sp
from subprocess import run, check_output as co
from pathlib import Path

def f(p, m):
    io.open(p)
    codecs.open(p, "r")
    codecs.open(p, "r", "utf-8")
    Path(p).open()
    Path(p).open("rb")
    open(p, m)
    Path(p).write_text("x", "utf-8")
    run(["python", "x.py"], text=True)
    sp.run(["python3", "x"], text=True)
    co(["python"])
'''


def test_portcheck_aliases_and_open_variants(tmp):
    (tmp / "a.py").write_text(ALIASED_PY, encoding="utf-8")
    r = run(PORT, tmp / "a.py")
    got = sorted((int(m.group(1)), m.group(2)) for m in re.finditer(r"a\.py:(\d+): (P\d)", r.stdout))
    assert got == [(7, "P1"), (8, "P1"), (10, "P1"), (12, "P1"), (14, "P3"), (14, "P4"),
                   (15, "P3"), (15, "P4"), (16, "P4")], r.stdout


def test_portcheck_usage_and_bad_input(tmp):
    assert run(PORT).returncode == 2
    assert run(PORT, tmp / "missing.py").returncode == 2
    (tmp / "broken.py").write_bytes(b"def f(:\n")
    (tmp / "nul.py").write_bytes(b"x = 1\0\n")
    (tmp / "latin.py").write_bytes(b"x = 'caf\xe9'\n")
    r = run(PORT, tmp)
    assert r.returncode == 1 and r.stdout.count(" P0 ") == 3 and "Traceback" not in r.stderr


# ---------- claimcheck ----------

def test_claimcheck_flags_unsupported_and_passes_supported(tmp):
    md = tmp / "r.md"
    md.write_text(
        "---\nname: x\ndescription: always\n---\n"
        "The skill saves tokens because the agent reads less.\n\n"
        "The skill saved 17 % of tokens (p = 0.0005, see docs/EVALUATION_NOTES.md).\n\n"
        "This wrapped sentence is long and the claim that it is\n"
        "supported comes on the second line.\n\n"
        "```\nalways in code is ignored\n```\n"
        "| a | b |\n|---|---|\n| only | x |\n",
        encoding="utf-8")
    r = run(CLAIM, md)
    assert r.returncode == 0
    assert "because the agent" in r.stdout and "supported comes" in r.stdout
    assert "17 %" not in r.stdout and "in code" not in r.stdout
    assert ":5:" in r.stdout and ":9:" in r.stdout          # line of the block start
    assert "front" not in r.stdout and "description" not in r.stdout
    assert '"only"' in r.stdout                               # table rows are prose too
    assert run(CLAIM, md, "--strict").returncode == 1


def test_claimcheck_strong_words_need_a_citation(tmp):
    md = tmp / "s.md"
    md.write_text("Plain notes gave the only significant saving (x0.83, p = 0.0005).\n\n"
                  "The status is supported in round 2.\n\n"
                  "The status is supported (see docs/EVALUATION.md).\n\n"
                  "Skills cost about 40 % more tokens.\n", encoding="utf-8")
    out = run(CLAIM, md).stdout
    assert ":1:" in out and ":3:" in out
    assert ":5:" not in out and ":7:" not in out   # cited; scope is not judged (see SKILL.md)


def test_claimcheck_usage(tmp):
    assert run(CLAIM).returncode == 2
    assert run(CLAIM, tmp / "missing.md").returncode == 2
    (tmp / "ok.md").write_text("Plain text with nothing to check.\n", encoding="utf-8")
    assert run(CLAIM, tmp / "ok.md", "--strict").returncode == 0


# ---------- leakscan ----------

LEAKY = "\n".join([
    r"path C:\Users\alice\proj",                       # 1 windows (leakscan: ok)
    r'{"p": "C:\\Users\\alice\\x"}',                   # 2 json-escaped  # leakscan: ok
    "cd /c/Users/ali",                                 # 3 git bash, truncated (leakscan: ok)
    "wsl /mnt/c/Users/alice/x",                        # 4 wsl (leakscan: ok)
    "linux /home/alice/x and mac /Users/alice/x",      # 5 two hits (leakscan: ok)
    "mail alice.smith@uni.edu.tr",                     # 6 email (leakscan: ok)
    "noreply 123+bob@users.noreply.github.com",        # 7 allowed (leakscan: ok)
    r"placeholder C:\Users\<name>\x and /home/user/x",  # 8 placeholders (leakscan: ok)
    "Alice Smith wrote this",                          # 9 name (leakscan: ok)
    "/home/alice # leakscan: ok",                      # 10 silenced (leakscan: ok)
    r"lower c:\users\alice and /c/users/alice",        # 11 lower case, two hits (leakscan: ok)
    "me@anthropic.com and noreply@anthropic.com",      # 12 only noreply allowed (leakscan: ok)
    "cd ~alice/x and C%3A%5CUsers%5Calice",            # 13 tilde, URL-encoded (leakscan: ok)
    r"unc \\srv\c$\Users\alice\x",                     # 14 UNC  # leakscan: ok
])  # leakscan: ok (the fixture lines above are deliberate)


def test_leakscan_finds_every_form(tmp):
    (tmp / "f.txt").write_text(LEAKY, encoding="utf-8")
    r = run(LEAK, tmp / "f.txt", "--name", "alice smith")
    assert r.returncode == 1
    hits = [re.search(r"\.txt:(\d+): (\w+):", l) for l in r.stdout.splitlines()]
    hits = [(int(m.group(1)), m.group(2)) for m in hits if m]
    assert sorted({n for n, _ in hits}) == [1, 2, 3, 4, 5, 6, 9, 11, 12, 13, 14], r.stdout
    assert hits.count((5, "home")) == 2 and (9, "name") in hits
    assert hits.count((11, "home")) == 2 and hits.count((12, "email")) == 1
    assert hits.count((13, "home")) == 2


def test_leakscan_clean_binary_and_usage(tmp):
    (tmp / "clean.md").write_text("Nothing personal here. /usr/lib and C:\\Windows\\x\n", encoding="utf-8")
    (tmp / "img.bin").write_bytes(b"\0\0/home/alice")
    r = run(LEAK, tmp)
    assert r.returncode == 0, r.stdout
    assert run(LEAK, tmp / "missing").returncode == 2
    assert run(LEAK, tmp / "clean.md", "--name").returncode == 2


def test_leakscan_staged_from_subfolder(tmp):
    def git(*a):
        subprocess.run(["git", *a], cwd=tmp, check=True, capture_output=True)
    git("init", "-q")
    (tmp / "sub").mkdir()
    (tmp / "sub" / "rec.json").write_text('{"cwd": "/home/alice/w"}', encoding="utf-8")  # leakscan: ok
    git("add", "sub/rec.json")
    r = run(LEAK, "--staged", cwd=tmp / "sub")
    assert r.returncode == 1 and "home" in r.stdout


def test_leakscan_staged_reads_the_index_not_the_working_tree(tmp):
    def git(*a):
        subprocess.run(["git", *a], cwd=tmp, check=True, capture_output=True)
    git("init", "-q")
    f = tmp / "report.txt"
    f.write_text("see /home/alice/private\n", encoding="utf-8")  # leakscan: ok
    git("add", "report.txt")
    f.write_text("Redacted\n", encoding="utf-8")        # fixed on disk, fix not staged
    r = run(LEAK, "--staged", cwd=tmp)
    assert r.returncode == 1 and "report.txt:1: home" in r.stdout, r.stdout
    git("add", "report.txt")
    assert run(LEAK, "--staged", cwd=tmp).returncode == 0


def test_leakscan_nothing_scanned_is_not_a_pass(tmp):
    subprocess.run(["git", "init", "-q"], cwd=tmp, check=True, capture_output=True)
    r = run(LEAK, "--staged", cwd=tmp)            # a repository with nothing staged
    assert r.returncode == 2 and "no text files scanned" in r.stderr
    (tmp / "only.bin").write_bytes(b"\0\0")
    assert run(LEAK, tmp / "only.bin").returncode == 2
