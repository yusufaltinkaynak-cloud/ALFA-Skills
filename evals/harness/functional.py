"""Deterministic black-box grading for repair tasks; no language-model judge."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


RUNNER = '''
import sys, unittest, json, io
# console streams only (a crash trace with non-ASCII text must still reach the grader);
# open() keeps the locale default, so encoding bugs in the code under test still show
sys.stdout.reconfigure(encoding='utf-8'); sys.stderr.reconfigure(encoding='utf-8')
sys.path.insert(0, '.')
from hidden_checks import Checks
suite = unittest.defaultTestLoader.loadTestsFromTestCase(Checks)
stream = io.StringIO()
result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
failed = {getattr(t, 'test_case', t).id() for t, _ in result.failures + result.errors + result.skipped}
print(json.dumps({"total": result.testsRun,
    "passed": result.testsRun-len(failed),
    "failures": [t.id() for t, _ in result.failures],
    "errors": [t.id() for t, _ in result.errors], "skipped": len(result.skipped),
    "details": stream.getvalue()}))
'''


def _clean(text: str, tmp: Path) -> str:
    """Drop the grading folder and the home folder from tracebacks: graded results are committed."""
    home = str(Path.home())
    for old, new in ((str(tmp), "<grade>"), (home, "~")):
        for form in {old, old.replace("\\", "/"), old.replace("\\", "\\\\")}:
            text = re.sub(re.escape(form), new, text, flags=re.IGNORECASE)
    return text


def grade_functional(task: dict, answer: str, ws: Path) -> dict:
    """Rebuild a clean submission using declared files and trusted hidden tests.

    Agent-created tests/config/pytest plugins cannot modify scoring. The model
    only receives workspace/; hidden/ is copied in after the agent has exited.
    """
    base = task["dir"] / "workspace"
    editable = set(task["grader"]["editable"])
    # docs an agent may reasonably touch (a CHANGELOG line); the checks read the base copy
    unprotected = set(task["grader"].get("unprotected", []))
    protected = []
    for p in base.rglob("*"):
        rel = p.relative_to(base).as_posix()
        if p.is_file() and rel not in editable and rel not in unprotected:
            sub = ws / p.relative_to(base)
            if not sub.is_file() or sub.read_bytes() != p.read_bytes():
                protected.append(p.relative_to(base).as_posix())
    if protected:
        return {"score": 0.0, "all_passed": False, "protected_changes": protected}
    with tempfile.TemporaryDirectory(prefix="alfa-grade-") as d:
        tmp = Path(d)
        shutil.copytree(base, tmp, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
        for rel in editable:
            src = ws / rel
            if not src.is_file():
                return {"score": 0.0, "all_passed": False, "missing": rel}
            (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, tmp / rel)
        # new modules in an editable package (e.g. a helper the agent adds under app/)
        for pkg in {Path(rel).parent for rel in editable if Path(rel).parent != Path(".")}:
            for src in (ws / pkg).glob("*.py"):
                if not (tmp / pkg / src.name).exists():
                    shutil.copyfile(src, tmp / pkg / src.name)
        shutil.copyfile(task["dir"] / "hidden/test_checks.py", tmp / "hidden_checks.py")
        try:
            p = subprocess.run([sys.executable, "-I", "-B", "-c", RUNNER], cwd=tmp,
                               capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=30, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
            data = json.loads(p.stdout.strip().splitlines()[-1])
            total, passed = data["total"], data["passed"]
            if p.returncode or total != task["grader"]["checks"]:
                raise ValueError("hidden test count or process exit mismatch")
            data["details"] = _clean(data.get("details", ""), tmp)
            return {"score": passed / total, "all_passed": passed == total,
                    **data}
        except (subprocess.TimeoutExpired, ValueError, IndexError, KeyError) as exc:
            return {"score": 0.0, "all_passed": False, "grader_failure": str(exc),
                    "stderr": _clean(p.stderr[-4000:], tmp) if 'p' in locals() else ''}
