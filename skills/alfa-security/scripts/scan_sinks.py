#!/usr/bin/env python3
"""List potentially dangerous sinks in source files (a map for manual review).

Standard library only. Every hit still needs a source->sink trace; absence of
hits does NOT mean the code is safe (authorisation flaws are invisible here).

Usage: python scan_sinks.py <path> [<path> ...]
"""
import re
import sys
from pathlib import Path

PATTERNS = [
    ("sql-string", r"(execute|executemany|raw|query)\s*\(\s*(f[\"']|[\"'][^\"']*[\"']\s*(%|\+|\.format))"),
    ("sql-concat", r"(SELECT|INSERT|UPDATE|DELETE)\b[^\n]*[\"']\s*(\+|%)"),
    ("shell", r"shell\s*=\s*True|os\.system\(|os\.popen\(|subprocess\.getoutput|child_process\.exec\("),
    ("eval", r"\beval\(|\bexec\(|new Function\("),
    ("deserialize", r"pickle\.loads?\(|yaml\.load\((?![^)]*SafeLoader)|marshal\.loads|unserialize\("),
    ("path", r"open\([^)]*(request|args|params|filename|path)|send_file\(|os\.path\.join\([^)]*(request|filename|name)"),
    ("template", r"render_template_string\(|\|\s*safe\b|innerHTML\s*=|dangerouslySetInnerHTML"),
    ("redirect", r"redirect\([^)]*(request|next|url)"),
    ("weak-hash", r"hashlib\.(md5|sha1)\(|createHash\(['\"](md5|sha1)"),
    ("random-token", r"random\.(random|randint|choice)\("),
    ("secret", r"(api[_-]?key|secret|password|token)\s*=\s*[\"'][^\"']{6,}[\"']"),
    ("debug", r"debug\s*=\s*True|DEBUG\s*=\s*True"),
    ("compare-secret", r"(token|secret|signature|password)\w*\s*==\s*"),
    ("xml", r"etree\.(parse|fromstring)\(|XMLParser\("),
    ("fetch-url", r"requests\.(get|post)\([^)]*(request|url)|urlopen\("),
]
SKIP_DIRS = {".git", "node_modules", "venv", ".venv", "__pycache__", "dist", "build", ".tox"}
EXTS = {".py", ".js", ".ts", ".jsx", ".tsx", ".php", ".rb", ".go", ".java", ".cs"}


def scan(path: Path):
    if not path.exists():
        raise SystemExit(f"path not found: {path}")
    files = [path] if path.is_file() else [
        p for p in path.rglob("*") if p.suffix in EXTS and not (set(p.relative_to(path).parts) & SKIP_DIRS)]
    for f in sorted(files):
        try:
            lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for n, line in enumerate(lines, 1):
            for tag, pat in PATTERNS:
                if re.search(pat, line, re.IGNORECASE):
                    yield f, n, tag, line.strip()[:120]


def main(argv):
    hits = 0
    for arg in argv[1:] or ["."]:
        for f, n, tag, text in scan(Path(arg)):
            hits += 1
            print(f"{f}:{n}: [{tag}] {text}")
    print(f"{hits} hit(s). Trace each one; also review authorisation manually.")


if __name__ == "__main__":
    main(sys.argv)
