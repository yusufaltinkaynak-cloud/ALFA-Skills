#!/usr/bin/env python3
"""Optional Claude Code PostToolUse hook: after an edit, point the agent at map notes that
rest on the edited file and are now stale. It never edits the map and never fails the tool
call: on any problem it stays silent and exits 0.

Install (project .claude/settings.json), see ../references/hook.md.
"""
from __future__ import annotations

import io
import json
import os
import sys
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

MAX_LISTED = 10


def main() -> int:
    try:
        event = json.load(sys.stdin)
        path = (event.get("tool_input") or {}).get("file_path")
        cwd = Path(event.get("cwd") or ".")
        root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or cwd).resolve()
        if not path or not (root / ".alfa" / "map.md").exists():
            return 0
        if not Path(path).is_absolute():
            path = str((cwd / path).resolve())
        import map as amap  # noqa: E402  (bundled next to this file)
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = amap.main(["--root", str(root), "check", "--files", path])
        if code == 1:
            lines = [ln for ln in buf.getvalue().splitlines() if ln.startswith("N")]
            shown = lines[:MAX_LISTED]
            if len(lines) > MAX_LISTED:
                shown.append(f"... and {len(lines) - MAX_LISTED} more (run `map.py check`)")
            msg = ("alfa-map: these map notes rest on the file you just changed and may be out of date. "
                   "Before finishing, fix each with `map.py edit`, `confirm` or `drop`:\n" + "\n".join(shown))
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": msg}}))
    except BaseException:  # noqa: BLE001 - a hook must never break the agent's tool call
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
