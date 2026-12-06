"""Append benchmark run records for publication. See SPEC.md."""
import getpass
import json
import os
import re

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def _home_forms():
    home = os.path.expanduser("~")
    forms = {home, home.replace("\\", "/"), json.dumps(home)[1:-1], json.dumps(home.replace("\\", "/"))[1:-1]}
    return sorted(forms, key=len, reverse=True)


def scrub(text):
    for h in _home_forms():
        text = re.sub(re.escape(h), "~", text, flags=re.I)
    text = EMAIL.sub("<email>", text)
    try:
        user = getpass.getuser()
    except Exception:
        user = ""
    if len(user) >= 3:
        text = re.sub(re.escape(user), "<user>", text, flags=re.I)
    return text


def record(cmd, cwd, exit_code, stdout, out_path):
    # scrub before cutting, so a cut never leaves part of a name behind
    head = scrub(stdout)[:200]
    rec = {"cmd": [scrub(str(c)) for c in cmd], "cwd": scrub(str(cwd)).replace("\\", "/"),
           "exit": int(exit_code), "stdout_head": head}
    with open(out_path, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
