#!/usr/bin/env python3
"""Install, list or uninstall ALFA-Skills for Claude Code and/or OpenAI Codex.

Skill directories (Agent Skills standard):
  Claude Code  user:    ~/.claude/skills/<skill>       project: <dir>/.claude/skills/<skill>
  Codex        user:    ~/.agents/skills/<skill>       project: <dir>/.agents/skills/<skill>

A manifest (.alfa-skills-manifest.json) is written next to the installed
skills. `uninstall` removes only directories listed in that manifest, so it
never deletes skills it did not install. Existing directories that were not
installed by ALFA-Skills are left alone unless --force is given.

Examples:
  python scripts/install.py install                       # default set, both agents, user scope
  python scripts/install.py install --all                 # also the opt-in skills (see OPT_IN)
  python scripts/install.py install --agent claude --project .
  python scripts/install.py install --skills alfa-auditor,alfa-tester
  python scripts/install.py list
  python scripts/install.py uninstall --agent codex
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_SRC = ROOT / "skills"
MANIFEST = ".alfa-skills-manifest.json"
AGENT_DIRS = {"claude": ".claude", "codex": ".agents"}
# Installed only when named or with --all: map and notes cost more tokens than plain notes;
# the others showed no lasting measured benefit (docs/REDESIGN.md, "Default set rule").
OPT_IN = {"alfa-map", "alfa-notes", "alfa-auditor", "alfa-security", "alfa-scientist", "alfa-memory",
          "alfa-director", "alfa-integrator", "alfa-migrator", "alfa-debugger", "alfa-optimizer"}
SAFE_NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")


def available_skills() -> list[str]:
    return sorted(d.name for d in SKILLS_SRC.iterdir() if (d / "SKILL.md").is_file())


def target_dirs(agent: str, project: str | None, home: Path) -> list[Path]:
    agents = list(AGENT_DIRS) if agent == "both" else [agent]
    base = Path(project).resolve() if project else home
    return [base / AGENT_DIRS[a] / "skills" for a in agents]


def read_manifest(dest: Path) -> dict:
    f = dest / MANIFEST
    if f.exists():
        data = json.loads(f.read_text(encoding="utf-8"))
        # never trust names read from disk for rmtree: keep only plain skill names
        data["skills"] = [s for s in data.get("skills", []) if isinstance(s, str) and SAFE_NAME.fullmatch(s)]
        # skills installed by name (--skills) or with --all; others came with the default set
        legacy = "chosen" not in data
        data["chosen"] = [s for s in data.get("chosen", []) if s in data["skills"]]
        if legacy:
            # Written before 0.3.0, when choices were not recorded. alfa-map and alfa-notes were
            # never in a default set, so if they are installed the user chose them.
            data["chosen"] = sorted(set(data["skills"]) & {"alfa-map", "alfa-notes"})
        return data
    return {"version": None, "skills": [], "chosen": []}


def write_manifest(dest: Path, data: dict) -> None:
    if data["skills"]:
        (dest / MANIFEST).write_text(json.dumps(data, indent=2), encoding="utf-8")
    elif (dest / MANIFEST).exists():
        (dest / MANIFEST).unlink()


def install(dest: Path, skills: list[str], version: str, force: bool, by_name: bool = False) -> list[str]:
    dest.mkdir(parents=True, exist_ok=True)
    manifest = read_manifest(dest)
    owned = set(manifest["skills"])
    chosen = set(manifest["chosen"])
    done = []
    for s in skills:
        out = dest / s
        if out.exists():
            if s not in owned and not force:
                print(f"  skip {out} (exists and was not installed by ALFA-Skills; use --force)")
                continue
        owned.add(s)  # record ownership first so a failed copy is still cleaned by uninstall
        if by_name:
            chosen.add(s)
        write_manifest(dest, {"version": version, "skills": sorted(owned), "chosen": sorted(chosen & owned)})
        if out.exists():
            shutil.rmtree(out)
        shutil.copytree(SKILLS_SRC / s, out, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        done.append(s)
    write_manifest(dest, {"version": version, "skills": sorted(owned), "chosen": sorted(chosen & owned)})
    return done


def uninstall(dest: Path, skills: list[str] | None) -> list[str]:
    manifest = read_manifest(dest)
    owned = set(manifest["skills"])
    remove = owned if skills is None else owned & set(skills)
    for s in sorted(remove):
        path = dest / s
        if path.exists():
            shutil.rmtree(path)
    left = owned - remove
    write_manifest(dest, {"version": manifest["version"], "skills": sorted(left),
                          "chosen": sorted(set(manifest["chosen"]) & left)})
    return sorted(remove)


def main(argv: list[str] | None = None, home: Path | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["install", "uninstall", "list"])
    ap.add_argument("--agent", choices=["claude", "codex", "both"], default="both")
    ap.add_argument("--project", help="install into this project folder instead of your home folder")
    ap.add_argument("--skills", help="comma-separated subset (default: all except opt-in skills; "
                                     "opt-in skills named here stay on later default installs)")
    ap.add_argument("--all", action="store_true", help="install every skill, including the opt-in ones")
    ap.add_argument("--force", action="store_true", help="overwrite same-named skills not installed by us")
    args = ap.parse_args(argv)
    home = home or Path.home()
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    all_skills = available_skills()
    chosen = None
    if args.all and (args.action != "install" or args.skills is not None):
        print("--all works only with install and without --skills")
        return 2
    if args.skills is not None:
        chosen = [s.strip() for s in args.skills.split(",") if s.strip()]
        if not chosen:
            print("--skills was given but is empty")
            return 2
        unknown = set(chosen) - set(all_skills)
        if unknown and args.action == "install":
            print(f"unknown skills: {sorted(unknown)}; available: {all_skills}")
            return 2

    for dest in target_dirs(args.agent, args.project, home):
        if args.action == "install":
            m = read_manifest(dest)
            # Skills this tool installed earlier that no longer exist in the repo were removed
            # from the project; take them out instead of leaving a stale copy behind.
            gone = sorted(set(m["skills"]) - set(all_skills))
            if gone:
                uninstall(dest, gone)
                print(f"removed {len(gone)} skill(s) no longer in ALFA-Skills: {gone}")
            if chosen is None and not args.all:
                # Default run. Opt-in skills the user chose earlier (by name or --all) are kept
                # and updated; ones that only came with an older default set are removed, so an
                # upgrade gets the leaner set too.
                picked = set(m["chosen"]) & OPT_IN
                dropped = sorted((set(m["skills"]) & OPT_IN) - picked)
                if dropped:
                    uninstall(dest, dropped)
                    print(f"removed {len(dropped)} skill(s) that are now opt-in: {dropped}; "
                          f"reinstall any with: install --skills <name>")
                default = [s for s in all_skills if s not in OPT_IN or s in picked]
                done = install(dest, default, version, args.force)
            else:
                done = install(dest, chosen or all_skills, version, args.force, by_name=True)
            print(f"installed {len(done)} skill(s) v{version} -> {dest}")
        elif args.action == "uninstall":
            done = uninstall(dest, chosen)
            print(f"removed {len(done)} skill(s) from {dest}")
        else:
            m = read_manifest(dest)
            print(f"{dest}: v{m['version']} {m['skills'] or '(none)'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
