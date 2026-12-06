"""Tidy the team's meeting-notes files. See SPEC.md."""

BOM = "﻿"


def _read(path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


def tidy(path):
    text = _read(path)
    bom = text.startswith(BOM)
    if bom:
        text = text[1:]
    lines = text.splitlines(keepends=True)
    out, changed = [], 0
    for line in lines:
        body = line.rstrip("\r\n")
        end = line[len(body):]
        new = body.rstrip(" \t")
        changed += new != body
        out.append(new + end)
    while out and out[-1].strip(" \t\r\n") == "":
        out.pop()
    result = (BOM if bom else "") + "".join(out)
    if result != (BOM if bom else "") + text:
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(result)
    return changed


def title(path):
    text = _read(path).lstrip(BOM)
    for line in text.splitlines():
        if line.strip():
            return line.strip()
    return ""
