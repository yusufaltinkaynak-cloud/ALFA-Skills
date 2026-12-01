#!/usr/bin/env python3
"""Validate every skill in skills/ against the Agent Skills specification.

Rules implemented (https://agentskills.io/specification):
  * SKILL.md starts with YAML frontmatter.
  * name: 1-64 chars, [a-z0-9-], no leading/trailing hyphen, no "--",
    must equal the parent directory name.
  * description: 1-1024 chars.
  * compatibility (optional): 1-500 chars.
  * metadata (optional): mapping of string -> string.
  * allowed-tools (optional): string.
  * body: recommended < 500 lines (error here, so we keep ourselves honest).
Project rules (ALFA-Skills):
  * every relative link in SKILL.md points to a file that exists;
  * metadata.version matches the repository VERSION file.

Usage: python scripts/validate.py [skills_dir]
Exit code 0 = all valid, 1 = errors.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
KNOWN_FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
MAX_BODY_LINES = 500


def split_frontmatter(text: str) -> tuple[dict, str]:
    lines = text.replace("\r\n", "\n").split("\n")
    if lines[0].strip() != "---":
        raise ValueError("SKILL.md must start with a '---' line (YAML frontmatter)")
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].rstrip() == "---")
    except StopIteration:
        raise ValueError("frontmatter is not closed with a '---' line") from None
    head = "\n".join(lines[1:end])
    body = "\n".join(lines[end + 1:])
    data = yaml.safe_load(head) or {}
    if not isinstance(data, dict):
        raise ValueError("frontmatter must be a YAML mapping")
    return data, body


def validate_skill(skill_dir: Path, version: str | None) -> list[str]:
    errors: list[str] = []
    md = skill_dir / "SKILL.md"
    if not md.is_file():
        return [f"{skill_dir.name}: missing SKILL.md"]
    try:
        fm, body = split_frontmatter(md.read_text(encoding="utf-8"))
    except (ValueError, yaml.YAMLError) as exc:
        return [f"{skill_dir.name}: {exc}"]

    p = skill_dir.name
    name = fm.get("name")
    if not isinstance(name, str) or not name:
        errors.append(f"{p}: 'name' is required")
    else:
        if len(name) > 64:
            errors.append(f"{p}: name longer than 64 chars")
        if not NAME_RE.fullmatch(name):
            errors.append(f"{p}: name '{name}' must be lowercase a-z0-9 and single hyphens")
        if name != skill_dir.name:
            errors.append(f"{p}: name '{name}' must match directory name")

    desc = fm.get("description")
    if not isinstance(desc, str) or not desc.strip():
        errors.append(f"{p}: 'description' is required")
    elif len(desc) > 1024:
        errors.append(f"{p}: description is {len(desc)} chars (max 1024)")

    comp = fm.get("compatibility", "absent")
    if comp != "absent" and (not isinstance(comp, str) or not 1 <= len(comp) <= 500):
        errors.append(f"{p}: compatibility must be 1-500 chars")

    meta = fm.get("metadata")
    if meta is not None:
        if not isinstance(meta, dict) or not all(
            isinstance(k, str) and isinstance(v, str) for k, v in meta.items()
        ):
            errors.append(f"{p}: metadata must map strings to strings (quote versions)")
        elif version and meta.get("version") != version:
            errors.append(f"{p}: metadata.version {meta.get('version')!r} != VERSION {version!r}")

    tools = fm.get("allowed-tools")
    if tools is not None and not isinstance(tools, str):
        errors.append(f"{p}: allowed-tools must be a space-separated string")

    unknown = set(fm) - KNOWN_FIELDS
    if unknown:  # clients may define extension fields: warn, do not fail
        print(f"  warning {p}: fields outside the core spec {sorted(unknown)}")

    n_lines = body.count("\n") + 1
    if n_lines >= MAX_BODY_LINES:
        errors.append(f"{p}: body has {n_lines} lines (keep under {MAX_BODY_LINES})")

    for target in LINK_RE.findall(body):
        if "://" in target or target.startswith("mailto:"):
            continue
        resolved = (skill_dir / target).resolve()
        if skill_dir.resolve() not in resolved.parents:
            errors.append(f"{p}: link '{target}' points outside the skill directory")
        elif not resolved.exists():
            errors.append(f"{p}: broken relative link '{target}'")
    return errors


def main(argv: list[str]) -> int:
    root = Path(__file__).resolve().parent.parent
    skills_dir = Path(argv[1]) if len(argv) > 1 else root / "skills"
    version_file = root / "VERSION"
    version = version_file.read_text().strip() if version_file.exists() else None
    dirs = sorted(d for d in skills_dir.iterdir() if d.is_dir())
    if not dirs:
        print(f"no skills found in {skills_dir}")
        return 1
    all_errors: list[str] = []
    for d in dirs:
        errs = validate_skill(d, version)
        all_errors += errs
        print(f"{'OK  ' if not errs else 'FAIL'} {d.name}")
    for e in all_errors:
        print("  -", e)
    return 1 if all_errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
