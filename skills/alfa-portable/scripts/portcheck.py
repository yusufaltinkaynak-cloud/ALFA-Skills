#!/usr/bin/env python3
"""Flag Python code that works on one platform and breaks on another.

Checks (AST based, so comments and strings are not mistaken for code):
  P1  open() in text mode without encoding=        -> uses the locale (cp1252 on Windows)
  P2  Path.read_text()/write_text() without encoding
      (.open() is checked on Path(...) and on names like p, f, *path, *file, *dir, *root;
      .open() on other receivers is skipped, so gzip/tarfile/zipfile/os are not flagged)
  P3  subprocess text mode (text=/universal_newlines=True) without encoding=
  P4  a bare "python" or "python3" as the program of a subprocess call; use sys.executable
  P5  str.splitlines() on file text that is later rewritten loses CRLF; flagged only when
      the same function also writes a file, as a prompt to check line endings

A finding is a lead, not proof. Silence one line with a trailing "# portcheck: ok".
Usage: portcheck.py PATH [PATH ...]   (files or directories; *.py files are scanned)
Exit 1 if anything is flagged, 2 on a usage error. Python standard library only.
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

SUBPROCESS_FUNCS = {"run", "call", "check_call", "check_output", "Popen"}
TRUE_KW = {"text", "universal_newlines"}


def kw(call: ast.Call, name: str):
    return next((k.value for k in call.keywords if k.arg == name), None)


def is_true(node) -> bool:
    return isinstance(node, ast.Constant) and node.value is True


def func_name(call: ast.Call) -> str:
    f = call.func
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        return f.attr
    return ""


def import_aliases(tree: ast.AST) -> tuple[set[str], set[str], set[str]]:
    """Names bound to the subprocess module, to its run-like functions, and to open-like
    functions (io.open, codecs.open), following `import x as y` and `from x import f as g`."""
    sub_mods, sub_funcs, open_funcs = {"subprocess"}, set(), {"open"}
    io_mods = {"io", "codecs"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name == "subprocess":
                    sub_mods.add(a.asname or a.name)
                elif a.name in ("io", "codecs"):
                    io_mods.add(a.asname or a.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            for a in node.names:
                if node.module == "subprocess" and a.name in SUBPROCESS_FUNCS:
                    sub_funcs.add(a.asname or a.name)
                elif node.module in ("io", "codecs") and a.name == "open":
                    open_funcs.add(a.asname or a.name)
    return sub_mods, sub_funcs, open_funcs | {f"{m}.open" for m in io_mods}


def dotted(f) -> str:
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name):
        return f"{f.value.id}.{f.attr}"
    return ""


PATH_CTORS = {"Path", "PurePath", "PosixPath", "WindowsPath", "pathlib.Path"}
PATHISH_NAME = re.compile(r"(^p$|path$|_p$|^f$|file$|_f$|root$|dir$)", re.I)


def is_path_like(node) -> bool:
    """True for Path(...) / pathlib.Path(...) / x / "name", or a variable whose name says it
    holds a path. Other .open() calls (gzip, tarfile, zipfile, os, webbrowser) are not Path.open."""
    if isinstance(node, ast.Call):
        return dotted(node.func) in PATH_CTORS
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        return is_path_like(node.left)
    if isinstance(node, ast.Name):
        return bool(PATHISH_NAME.search(node.id))
    if isinstance(node, ast.Attribute):
        return bool(PATHISH_NAME.search(node.attr))
    return False


def open_mode(call: ast.Call, positional: int = 1):
    if len(call.args) > positional:
        return call.args[positional]
    return kw(call, "mode")


def check_tree(tree: ast.AST) -> list[tuple[int, str, str]]:
    out: list[tuple[int, str, str]] = []
    writes_in: set[int] = set()       # ids of functions that write files
    splits: list[tuple[int, int]] = []  # (lineno, function id)
    sub_mods, sub_funcs, open_funcs = import_aliases(tree)

    def is_subprocess(call: ast.Call) -> bool:
        f = call.func
        if isinstance(f, ast.Attribute):
            return f.attr in SUBPROCESS_FUNCS and isinstance(f.value, ast.Name) and f.value.id in sub_mods
        return isinstance(f, ast.Name) and f.id in sub_funcs

    def visit(node, fn_id):
        for child in ast.iter_child_nodes(node):
            cid = id(child) if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) else fn_id
            if isinstance(child, ast.Call):
                name = func_name(child)
                full = dotted(child.func)
                # open(p, mode), io.open/codecs.open(p, mode), and Path(...).open(mode)
                path_open = (name == "open" and isinstance(child.func, ast.Attribute)
                             and full not in open_funcs and is_path_like(child.func.value))
                if full in open_funcs or path_open:
                    mode = open_mode(child, 0 if path_open else 1)
                    if mode is not None and not (isinstance(mode, ast.Constant) and isinstance(mode.value, str)):
                        if kw(child, "encoding") is None:
                            out.append((child.lineno, "P1", "open() mode not a literal; check text mode has encoding="))
                    else:
                        text_mode = mode is None or "b" not in mode.value
                        if text_mode and kw(child, "encoding") is None and not (full.endswith("codecs.open") and len(child.args) >= 3):
                            out.append((child.lineno, "P1", f"{full or 'open'}() in text mode without encoding="))
                        if mode is not None and set(mode.value) & set("wax+"):
                            writes_in.add(fn_id)
                elif name in ("read_text", "write_text") and isinstance(child.func, ast.Attribute):
                    positional = len(child.args) >= (1 if name == "read_text" else 2)
                    has_enc = kw(child, "encoding") is not None or positional
                    if not has_enc:
                        out.append((child.lineno, "P2", f"{name}() without encoding="))
                    if name == "write_text":
                        writes_in.add(fn_id)
                elif name in ("write_bytes",):
                    writes_in.add(fn_id)
                elif name == "splitlines":
                    splits.append((child.lineno, fn_id))
                if is_subprocess(child):
                    if any(is_true(kw(child, k)) for k in TRUE_KW) and kw(child, "encoding") is None:
                        out.append((child.lineno, "P3", "subprocess text mode without encoding="))
                    prog = child.args[0] if child.args else kw(child, "args")
                    first = prog.elts[0] if isinstance(prog, (ast.List, ast.Tuple)) and prog.elts else prog
                    if isinstance(first, ast.Constant) and isinstance(first.value, str) \
                            and first.value.split(" ")[0] in ("python", "python3"):
                        out.append((child.lineno, "P4", f'"{first.value.split(" ")[0]}" as program; use sys.executable'))
            visit(child, cid)

    visit(tree, id(tree))
    for line, fid in splits:
        if fid in writes_in:
            out.append((line, "P5", "splitlines() in a function that writes files; check CRLF is kept"))
    return sorted(out)


def check_file(path: Path) -> list[str]:
    try:
        src = path.read_bytes().decode("utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        return [f"{path}:0: P0 cannot read as UTF-8 ({exc.__class__.__name__})"]
    try:
        tree = ast.parse(src, filename=str(path))
    except (SyntaxError, ValueError, RecursionError) as exc:   # ValueError: NUL byte on 3.9-3.11
        return [f"{path}:{getattr(exc, 'lineno', 0) or 0}: P0 cannot parse ({exc.__class__.__name__}), not checked"]
    lines = src.splitlines()
    res = []
    for line, code, msg in check_tree(tree):
        text = lines[line - 1] if 0 < line <= len(lines) else ""
        if "portcheck: ok" not in text:
            res.append(f"{path}:{line}: {code} {msg}")
    return res


def iter_files(paths: list[str]):
    for p in map(Path, paths):
        if p.is_dir():
            yield from sorted(x for x in p.rglob("*.py") if ".git" not in x.parts and "__pycache__" not in x.parts)
        elif p.is_file():
            yield p
        else:
            raise FileNotFoundError(p)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2 if not argv else 0
    try:
        findings = [f for p in iter_files(argv) for f in check_file(p)]
    except FileNotFoundError as exc:
        print(f"not found: {exc}", file=sys.stderr)
        return 2
    for f in findings:
        print(f)
    print(f"{len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
