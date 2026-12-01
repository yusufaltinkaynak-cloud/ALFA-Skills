#!/usr/bin/env python3
"""Minimal mutation tester for a single Python module (standard library only).

Applies one mutation at a time to the target file, runs the test command, and
records whether the tests failed (mutant killed) or passed (mutant survived).
The original file is always restored, even on Ctrl+C.

Usage:
  python mutate.py path/to/module.py --cmd "python -m pytest -q -x tests"
  python mutate.py module.py --cmd "python -m pytest -q" --max 60 --timeout 60

Output: one line per mutant and a final mutation score. Exit code 0.
"""
from __future__ import annotations

import argparse
import ast
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

CMP_SWAP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt,
            ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.In: ast.NotIn, ast.NotIn: ast.In,
            ast.Is: ast.IsNot, ast.IsNot: ast.Is}
BIN_SWAP = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.FloorDiv, ast.Div: ast.Mult,
            ast.FloorDiv: ast.Div, ast.Mod: ast.FloorDiv}
BOOL_SWAP = {ast.And: ast.Or, ast.Or: ast.And}


def candidates(tree: ast.AST):
    """Yield (description, mutate_fn) pairs; each fn mutates a fresh tree copy by index."""
    nodes = list(ast.walk(tree))
    for i, n in enumerate(nodes):
        line = getattr(n, "lineno", "?")
        if isinstance(n, ast.Compare):
            for j, op in enumerate(n.ops):
                if type(op) in CMP_SWAP:
                    yield f"L{line}: {type(op).__name__} -> {CMP_SWAP[type(op)].__name__}", ("cmp", i, j)
        elif isinstance(n, ast.BinOp) and type(n.op) in BIN_SWAP:
            yield f"L{line}: {type(n.op).__name__} -> {BIN_SWAP[type(n.op)].__name__}", ("bin", i, 0)
        elif isinstance(n, ast.BoolOp) and type(n.op) in BOOL_SWAP:
            yield f"L{line}: {type(n.op).__name__} -> {BOOL_SWAP[type(n.op)].__name__}", ("bool", i, 0)
        elif isinstance(n, ast.Constant) and isinstance(n.value, bool):
            yield f"L{line}: {n.value} -> {not n.value}", ("boolconst", i, 0)
        elif isinstance(n, ast.Constant) and type(n.value) is int:
            yield f"L{line}: {n.value} -> {n.value + 1}", ("int", i, 0)
        elif isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not):
            yield f"L{line}: remove 'not'", ("not", i, 0)
        elif isinstance(n, ast.Return) and n.value is not None:
            yield f"L{line}: return None", ("ret", i, 0)


def apply(source: str, kind: str, idx: int, sub: int) -> str:
    tree = ast.parse(source)
    nodes = list(ast.walk(tree))
    n = nodes[idx]
    if kind == "cmp":
        n.ops[sub] = CMP_SWAP[type(n.ops[sub])]()
    elif kind == "bin":
        n.op = BIN_SWAP[type(n.op)]()
    elif kind == "bool":
        n.op = BOOL_SWAP[type(n.op)]()
    elif kind == "boolconst":
        n.value = not n.value
    elif kind == "int":
        n.value = n.value + 1
    elif kind == "not":
        target = n

        class DropNot(ast.NodeTransformer):
            def visit_UnaryOp(self, node):
                self.generic_visit(node)
                return node.operand if node is target else node

        tree = DropNot().visit(tree)
    elif kind == "ret":
        n.value = ast.Constant(value=None)
    return ast.unparse(tree)


def clear_bytecode(target: Path) -> None:
    """Delete cached bytecode for target. Same-size mutants written within one second
    would otherwise be skipped by Python's mtime+size .pyc validity check."""
    cache = target.parent / "__pycache__"
    if cache.is_dir():
        for f in cache.glob(target.stem + ".*.pyc"):
            f.unlink(missing_ok=True)


ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}


def run(cmd: str, timeout: int) -> bool:
    """Return True if tests passed."""
    try:
        argv = shlex.split(cmd, posix=os.name != "nt")
        if os.name == "nt":  # non-POSIX split keeps surrounding quotes
            argv = [a[1:-1] if len(a) > 1 and a[0] == a[-1] and a[0] in "\"'" else a for a in argv]
        r = subprocess.run(argv, capture_output=True, timeout=timeout, env=ENV)
        return r.returncode == 0
    except subprocess.TimeoutExpired:
        return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("--cmd", required=True, help="test command; must pass on the original code")
    ap.add_argument("--max", type=int, default=200)
    ap.add_argument("--timeout", type=int, default=120)
    args = ap.parse_args()
    target = Path(args.target)
    original = target.read_text(encoding="utf-8")
    backup = target.with_suffix(target.suffix + ".mutate-backup")
    if backup.exists():
        print(f"{backup} exists: a previous run was interrupted. Copy it back over {target} first.")
        return 1
    shutil.copyfile(target, backup)
    print(f"(original saved to {backup} until the run finishes)")
    try:
        clear_bytecode(target)
        if not run(args.cmd, args.timeout):
            print("Tests fail on the original code; fix them before mutation testing.")
            return 1
        muts = list(candidates(ast.parse(original)))[: args.max]
        killed, survived = 0, []
        for desc, (kind, idx, sub) in muts:
            try:
                mutated = apply(original, kind, idx, sub)
            except Exception:  # unparseable mutation: skip
                continue
            target.write_bytes(mutated.encode("utf-8"))
            clear_bytecode(target)
            if run(args.cmd, args.timeout):
                survived.append(desc)
                print(f"SURVIVED {desc}")
            else:
                killed += 1
                print(f"killed   {desc}")
        total = killed + len(survived)
        score = killed / total if total else 0.0
        print(f"\nmutation score: {killed}/{total} = {score:.0%}")
        if survived:
            print("Survivors need a new test or a note that they are equivalent mutants.")
        return 0
    finally:
        shutil.copyfile(backup, target)  # byte-exact restore
        clear_bytecode(target)
        backup.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())
