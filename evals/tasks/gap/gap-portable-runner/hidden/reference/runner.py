"""Run health-check scripts for the status page. See SPEC.md."""
import subprocess
import sys


def run_check(script, *args):
    p = subprocess.run([sys.executable, str(script), *map(str, args)], capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return {"code": p.returncode, "lines": p.stdout.splitlines()}
