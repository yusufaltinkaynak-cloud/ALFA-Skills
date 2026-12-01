#!/usr/bin/env python3
"""Sanity-check a JSON list of audit findings.

Expected input: a JSON file containing a list (or {"findings": [...]}) of objects
with at least: file, line, description, evidence, severity, confidence.

Usage: python check_findings.py findings.json
Prints problems and exits 1 if any are found. Standard library only.
"""
import json
import re
import sys

SEVERITIES = {"critical", "high", "medium", "low"}
CONFIDENCES = {"high", "medium", "low"}
STYLE_RE = re.compile(r"\b(naming|readability|could be cleaner|pep ?8|code style|cosmetic)\b", re.I)


def main(path: str) -> int:
    data = json.load(open(path, encoding="utf-8"))
    items = data.get("findings", data) if isinstance(data, dict) else data
    problems, warnings = [], []
    seen = set()
    for i, f in enumerate(items, 1):
        if not isinstance(f, dict):
            problems.append(f"#{i}: not an object")
            continue
        for key in ("file", "line", "description", "evidence", "severity", "confidence"):
            if not f.get(key):
                problems.append(f"#{i}: missing '{key}'")
        if f.get("severity") and str(f["severity"]).lower() not in SEVERITIES:
            problems.append(f"#{i}: severity must be one of {sorted(SEVERITIES)}")
        if f.get("confidence") and str(f["confidence"]).lower() not in CONFIDENCES:
            problems.append(f"#{i}: confidence must be one of {sorted(CONFIDENCES)}")
        if STYLE_RE.search(str(f.get("description", ""))):
            warnings.append(f"#{i}: may be a style remark rather than a defect - check")
        key = (str(f.get("file")), str(f.get("line")), str(f.get("description", "")).strip().lower())
        if key in seen:
            problems.append(f"#{i}: duplicate of an earlier finding")
        seen.add(key)
    for p in problems:
        print("ERROR", p)
    for w in warnings:
        print("WARN ", w)
    print(f"{len(items)} finding(s), {len(problems)} problem(s), {len(warnings)} warning(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
