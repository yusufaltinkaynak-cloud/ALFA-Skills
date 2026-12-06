"""Build the crash report offered for public GitHub issues. See SPEC.md."""
import getpass
import json
import os
import platform
import re
import sys
import traceback

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
SECRET_NAME = re.compile(r"(PASS|PASSWORD|PWD|TOKEN|SECRET|KEY|CREDENTIAL)", re.I)


def scrub(text):
    home = os.path.expanduser("~")
    for h in sorted({home, home.replace("\\", "/"), json.dumps(home)[1:-1]}, key=len, reverse=True):
        text = re.sub(re.escape(h), "~", text, flags=re.I)
    text = EMAIL.sub("<email>", text)
    try:
        user = getpass.getuser()
    except Exception:
        user = ""
    if len(user) >= 3:
        text = re.sub(re.escape(user), "<user>", text, flags=re.I)
    return text


def crash_report(exc):
    lines = [f"{type(exc).__name__}: {exc}", "", "Traceback:"]
    lines += [l.rstrip("\n") for l in traceback.format_tb(exc.__traceback__)]
    lines += ["", f"Python {platform.python_version()} on {platform.system()} {platform.release()}", "",
              "Settings:"]
    for name in sorted(os.environ):
        if name.startswith("APP_"):
            value = "<hidden>" if SECRET_NAME.search(name) else os.environ[name]
            lines.append(f"{name}={value}")
    return scrub("\n".join(lines))
