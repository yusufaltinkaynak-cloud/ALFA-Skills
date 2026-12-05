"""Tests for skills/alfa-notes/scripts/notes.py."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from test_tools import load

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills/alfa-notes/scripts/notes.py"
PY = sys.executable


@pytest.fixture
def proj():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d)
        (p / "billing").mkdir()
        (p / "billing/legacy.py").write_text("def vat(x):\n    return x * 0.2\n", encoding="utf-8")
        (p / "Makefile").write_text("test:\n\tpytest\n", encoding="utf-8")
        (p / "CLAUDE.md").write_text("# Demo\n\nHand-written rules stay.\n", encoding="utf-8")
        yield p


@pytest.fixture
def n():
    return load(SCRIPT)


def add_note(p: Path, line: str) -> None:
    text = (p / "CLAUDE.md").read_text(encoding="utf-8")
    end = "<!-- alfa-notes:end -->"
    (p / "CLAUDE.md").write_text(text.replace(end, line + "\n" + end), encoding="utf-8")


def hook(p: Path, event: dict) -> str:
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
    r = subprocess.run([PY, str(SCRIPT), "hook"], input=json.dumps(event), capture_output=True,
                       text=True, env={**env, "CLAUDE_PROJECT_DIR": str(p)})
    assert r.returncode == 0
    return r.stdout.strip()


def test_init_stamp_check_cycle(proj, n, capsys):
    r = ["--root", str(proj)]
    assert n.main(r + ["init"]) == 0
    assert n.main(r + ["init"]) == 0          # idempotent
    text = (proj / "CLAUDE.md").read_text(encoding="utf-8")
    assert text.startswith("# Demo\n\nHand-written rules stay.\n") and text.count("alfa-notes:start") == 1
    add_note(proj, "- VAT is computed in billing/legacy.py, not core.py. [billing/legacy.py]")
    add_note(proj, "- Run tests with make test. [`Makefile`, billing/legacy.py]")
    assert n.stamp(proj) == 3
    text = (proj / "CLAUDE.md").read_text(encoding="utf-8")
    h = n.file_hash(proj / "billing/legacy.py")
    assert f"[billing/legacy.py@{h}]" in text and f"[Makefile@{n.file_hash(proj / 'Makefile')}, billing/legacy.py@{h}]" in text
    assert n.stamp(proj) == 0
    capsys.readouterr()
    assert n.main(r + ["check"]) == 0
    (proj / "billing/legacy.py").write_text("def vat(x):\n    return x * 0.18\n", encoding="utf-8")
    assert n.main(r + ["check"]) == 1
    out = capsys.readouterr().out
    assert "VAT is computed" in out and "billing/legacy.py stale" in out
    assert n.main(r + ["check", "--files", "CLAUDE.md"]) == 0      # no note rests on it
    assert n.main(r + ["check", "--files", "Makefile"]) == 1       # second note rests on both files
    assert n.main(r + ["check", "--files", "billing/legacy.py"]) == 1
    # the agent confirms by writing the anchor again without a hash
    text = (proj / "CLAUDE.md").read_text(encoding="utf-8")
    (proj / "CLAUDE.md").write_text(text.replace(f"[billing/legacy.py@{h}]", "[billing/legacy.py]").replace(
        f"billing/legacy.py@{h}]", "billing/legacy.py]"), encoding="utf-8")
    assert n.stamp(proj) == 2
    assert n.main(r + ["check"]) == 0


def test_missing_outside_and_crlf(proj, n, capsys):
    n.main(["--root", str(proj), "init"])
    add_note(proj, "- Gone file. [old.py@deadbeef]")
    add_note(proj, "- Escapes. [../secret.txt]")
    add_note(proj, "- Not a note line, no anchors")
    raw = (proj / "CLAUDE.md").read_text(encoding="utf-8").replace("\n", "\r\n")
    (proj / "CLAUDE.md").write_bytes(raw.encode("utf-8"))
    assert n.stamp(proj) == 0
    assert b"\r\n" in (proj / "CLAUDE.md").read_bytes()
    capsys.readouterr()
    assert n.main(["--root", str(proj), "check"]) == 1
    out = capsys.readouterr().out
    assert "old.py missing" in out and "../secret.txt outside" in out and "Not a note" not in out
    # hash ignores line endings
    (proj / "a.txt").write_bytes(b"x\r\ny\r\n")
    (proj / "b.txt").write_bytes(b"x\ny\n")
    assert n.file_hash(proj / "a.txt") == n.file_hash(proj / "b.txt")


def test_lines_outside_block_are_ignored(proj, n):
    (proj / "CLAUDE.md").write_text("- a list item [billing/legacy.py]\n", encoding="utf-8")
    n.main(["--root", str(proj), "init"])
    assert n.stamp(proj) == 0
    assert (proj / "CLAUDE.md").read_text(encoding="utf-8").startswith("- a list item [billing/legacy.py]\n")


def test_agents_md_used_when_only_it_exists(proj, n):
    (proj / "CLAUDE.md").unlink()
    (proj / "AGENTS.md").write_text("# Agents\n", encoding="utf-8")
    n.main(["--root", str(proj), "init"])
    assert "alfa-notes:start" in (proj / "AGENTS.md").read_text(encoding="utf-8")
    assert not (proj / "CLAUDE.md").exists()


def test_hook_silent_when_fresh_and_reports_once(proj, n):
    assert hook(proj, {"hook_event_name": "SessionStart"}) == ""      # no block: silent
    n.main(["--root", str(proj), "init"])
    add_note(proj, "- VAT lives in billing/legacy.py. [billing/legacy.py]")
    assert hook(proj, {"hook_event_name": "SessionStart"}) == ""      # stamps, nothing stale
    assert "@" in (proj / "CLAUDE.md").read_text(encoding="utf-8")
    ev = {"hook_event_name": "PostToolUse", "session_id": f"t{os.getpid()}-{id(proj)}",
          "cwd": str(proj / "billing"), "tool_input": {"file_path": "legacy.py"}}
    assert hook(proj, ev) == ""
    (proj / "billing/legacy.py").write_text("changed\n", encoding="utf-8")
    out = json.loads(hook(proj, ev))["hookSpecificOutput"]
    assert out["hookEventName"] == "PostToolUse" and "VAT lives" in out["additionalContext"]
    assert hook(proj, ev) == ""                                     # same version: not repeated
    (proj / "billing/legacy.py").write_text("changed again\n", encoding="utf-8")
    assert "VAT lives" in hook(proj, ev)                            # new version: reported again
    start = json.loads(hook(proj, {"hook_event_name": "SessionStart"}))["hookSpecificOutput"]
    assert start["hookEventName"] == "SessionStart" and "VAT lives" in start["additionalContext"]
    # editing the notes file itself stamps new anchors and says nothing
    add_note(proj, "- Make target. [Makefile]")
    assert hook(proj, {"hook_event_name": "PostToolUse", "tool_input": {"file_path": str(proj / "CLAUDE.md")}}) == ""
    assert f"Makefile@{n.file_hash(proj / 'Makefile')}" in (proj / "CLAUDE.md").read_text(encoding="utf-8")


def test_hook_never_fails(proj):
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(proj)}
    for payload in ("not json", "", "[]"):
        r = subprocess.run([PY, str(SCRIPT), "hook"], input=payload, capture_output=True, text=True, env=env)
        assert r.returncode == 0 and r.stdout == ""


def test_setup_merges_hooks(proj, n):
    (proj / ".claude").mkdir()
    (proj / ".claude/settings.json").write_text(json.dumps({"model": "x", "hooks": {"PostToolUse": [
        {"matcher": "Bash", "hooks": [{"type": "command", "command": "echo hi"}]}]}}), encoding="utf-8")
    assert n.main(["--root", str(proj), "setup"]) == 0
    assert n.main(["--root", str(proj), "setup"]) == 0   # idempotent
    s = json.loads((proj / ".claude/settings.json").read_text(encoding="utf-8"))
    assert s["model"] == "x"
    post = s["hooks"]["PostToolUse"]
    assert post[0]["matcher"] == "Bash" and len(post) == 2 and post[1]["matcher"] == "Edit|Write|MultiEdit"
    assert len(s["hooks"]["SessionStart"]) == 1
    assert "\" hook " in s["hooks"]["SessionStart"][0]["hooks"][0]["command"]


# ---------- cases from the independent audit ----------

def test_noncanonical_anchor_still_matches_after_edit(proj, n):
    n.main(["--root", str(proj), "init"])
    add_note(proj, "- VAT here. [./billing//legacy.py]")
    assert n.stamp(proj) == 1
    assert "[billing/legacy.py@" in (proj / "CLAUDE.md").read_text(encoding="utf-8")
    (proj / "billing/legacy.py").write_text("changed\n", encoding="utf-8")
    assert n.problems(proj, [str(proj / "billing" / "legacy.py")])


def test_missing_end_marker_writes_nothing(proj, n, capsys):
    (proj / "CLAUDE.md").write_text("<!-- alfa-notes:start -->\n- a fact [Makefile]\n\n- [ ] task [Makefile]\n", encoding="utf-8")
    before = (proj / "CLAUDE.md").read_bytes()
    assert n.stamp(proj) == 0
    assert (proj / "CLAUDE.md").read_bytes() == before
    assert n.main(["--root", str(proj), "check"]) == 1
    assert "no end marker" in capsys.readouterr().out


def test_non_utf8_file_is_never_rewritten(proj, n):
    raw = "<!-- alfa-notes:start -->\n- Türkçe not [Makefile]\n<!-- alfa-notes:end -->\n".encode("cp1254")
    (proj / "CLAUDE.md").write_bytes(raw)
    assert n.stamp(proj) == 0
    assert (proj / "CLAUDE.md").read_bytes() == raw
    with pytest.raises(SystemExit):
        n.main(["--root", str(proj), "init"])


def test_init_and_stamp_keep_line_endings_and_other_lines(proj, n):
    original = "# Demo\r\n\r\nrule\x0cwith form feed\r\n"
    (proj / "CLAUDE.md").write_bytes(original.encode("utf-8"))
    n.main(["--root", str(proj), "init"])
    data = (proj / "CLAUDE.md").read_bytes()
    assert data.startswith(original.encode("utf-8")) and b"\n" not in data.replace(b"\r\n", b"")
    text = data.decode("utf-8").replace("<!-- alfa-notes:end -->", "- fact [Makefile]\r\n<!-- alfa-notes:end -->")
    (proj / "CLAUDE.md").write_bytes(text.encode("utf-8"))
    assert n.stamp(proj) == 1
    after = (proj / "CLAUDE.md").read_bytes()
    assert after.startswith(original.encode("utf-8")) and b"\n" not in after.replace(b"\r\n", b"")
    assert after.replace(b"@" + n.file_hash(proj / "Makefile").encode(), b"") == text.encode("utf-8")


def test_setup_refuses_bad_settings_without_side_effects(proj, n):
    (proj / ".claude").mkdir()
    (proj / ".claude/settings.json").write_text("{ not json", encoding="utf-8")
    before = (proj / "CLAUDE.md").read_bytes()
    with pytest.raises(SystemExit):
        n.main(["--root", str(proj), "setup"])
    assert (proj / "CLAUDE.md").read_bytes() == before
    (proj / ".claude/settings.json").write_bytes(b'\xef\xbb\xbf{"note": "\xc3\x96rnek"}')   # BOM + non-ASCII
    assert n.main(["--root", str(proj), "setup"]) == 0
    s = (proj / ".claude/settings.json").read_text(encoding="utf-8")
    assert "Örnek" in s and "python3" in s and "|| true" in s


def test_hook_with_root_flag_and_utf8_path(n):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "YÖNETİMİ proje"
        p.mkdir()
        (p / "a.py").write_text("x = 1\n", encoding="utf-8")
        (p / "CLAUDE.md").write_text("", encoding="utf-8")
        n.main(["--root", str(p), "init"])
        add_note(p, "- A note. [a.py]")
        n.stamp(p)
        (p / "a.py").write_text("x = 2\n", encoding="utf-8")
        ev = json.dumps({"hook_event_name": "PostToolUse", "session_id": f"u{os.getpid()}",
                         "tool_input": {"file_path": str(p / "a.py")}}).encode("utf-8")
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        r = subprocess.run([PY, str(SCRIPT), "hook", "--root", str(p)], input=ev, capture_output=True, env=env)
        assert r.returncode == 0 and b"A note." in r.stdout


@pytest.mark.skipif(sys.platform != "win32", reason="8.3 short names exist only on Windows")
def test_windows_short_path_root(n):
    import ctypes
    with tempfile.TemporaryDirectory() as d:
        long = Path(d) / "LongFolderNameForShortPath"
        long.mkdir()
        buf = ctypes.create_unicode_buffer(1024)
        ctypes.windll.kernel32.GetShortPathNameW(str(long), buf, 1024)
        short = Path(buf.value)
        if short == long or "~" not in str(short):
            pytest.skip("short names disabled on this volume")
        (long / "a.py").write_text("x = 1\n", encoding="utf-8")
        n.main(["--root", str(short), "init"])
        add_note(long, "- A note. [a.py]")
        assert n.stamp(short) == 1
        (long / "a.py").write_text("x = 2\n", encoding="utf-8")
        assert n.problems(short, [str(short / "a.py")])
