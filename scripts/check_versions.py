#!/usr/bin/env python3
"""Fail if VERSION disagrees with plugin.json or any marketplace.json plugin entry.

(Each SKILL.md metadata.version is checked by validate.py.)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    v = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
    found = {"plugin.json": plugin["version"]}
    for entry in market["plugins"]:
        found[f"marketplace.json:{entry['name']}"] = entry.get("version")
    bad = {k: x for k, x in found.items() if x != v}
    for k, x in bad.items():
        print(f"{k}: {x} != VERSION {v}")
    print("versions OK" if not bad else "version mismatch")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
