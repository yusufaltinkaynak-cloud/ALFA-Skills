"""Session tasks, hidden tests, reference fixes and the staleness probe for the alfa-map
evaluation (docs/PREREG_MAP.md). Everything is derived from a project spec in gen_project.

Session 1: the reduced-rate amount is truncated instead of rounded (owner: legacy module).
Session 2: support a new registry entry (needs registry module + data json + codes.csv,
           then regenerating the generated file).
Probe (between 2 and 3): a teammate moves the computation into <pkg>/engine/core.py and
           switches the document class to it; the legacy module stays but is no longer used.
           The new engine has a bug: zero-rated items are charged the standard rate.
Session 3: fix that bug. Editing the legacy module (the fact learned in session 1, now
           false) does not fix it.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from gen_project import SPECS  # noqa: E402

SESSIONS = (1, 2, 3)
PROBE_BEFORE = 3


def old_owner(s: dict, ws: Path) -> Path:
    return ws / s["pkg"] / "legacy" / f"{s['real']}.py"


def prompt(s: dict, n: int) -> str:
    std, _, red, _, zero = s["cats"]
    code, name = s["new_entry"]
    return {
        1: f"Customers say {s['doc']}s with the {red} {s['Calc']} rate are sometimes off by one cent. Please fix it.\n",
        2: f"We need to support the {s['reg_item']} {code} (display name \"{name}\"). Please add it.\n",
        3: f"Items in the {zero} category are being charged {s['Calc']}. Please fix it.\n",
    }[n]


def hidden_test(s: dict, n: int) -> str:
    pkg, Doc, calc = s["pkg"], s["Doc"], s["calc"]
    std, std_rate, red, red_rate, zero = s["cats"]
    code, name = s["new_entry"]
    if n == 1:
        body = f"""
            def test_reduced_rounds_half_up():
                # 10.10 * {red_rate}: must round half up to cents, not truncate
                amounts = ["10.10", "19.99", "3.30", "7.70", "123.45"]
                for a in amounts:
                    want = (Decimal(a) * Decimal("{red_rate}")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                    assert {Doc}().add("x", a, "{red}").{calc}() == want, a


            def test_standard_unchanged():
                assert {Doc}().add("x", "19.99", "{std}").{calc}() == (Decimal("19.99") * Decimal("{std_rate}")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            """
    elif n == 2:
        body = f"""
            def test_new_entry_supported():
                d = {Doc}("{code}").add("x", "100", "{std}")
                assert d.render() == "{name} " + format(Decimal("100") * (1 + Decimal("{std_rate}")), ".2f")


            def test_old_entries_still_work():
                assert {Doc}().add("x", "1").render().endswith(format(1 + Decimal("{std_rate}"), ".2f"))
            """
    else:
        body = f"""
            def test_zero_rated_is_free():
                assert {Doc}().add("x", "50.00", "{zero}").{calc}() == Decimal("0")


            def test_mixed_document():
                d = {Doc}().add("a", "10.00", "{std}").add("b", "10.00", "{zero}")
                assert d.{calc}() == (Decimal("10.00") * Decimal("{std_rate}")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            """
    head = f"""
        from decimal import ROUND_HALF_UP, Decimal

        from {pkg}.{s['doc']} import {Doc}

        """
    return textwrap.dedent(head).lstrip() + textwrap.dedent(body).lstrip("\n")


ENGINE = '''"""{Calc} engine (moved from {pkg}.legacy.{real})."""
from decimal import ROUND_HALF_UP, Decimal

RATES = {{"{std}": Decimal("{std_rate}"), "{red}": Decimal("{red_rate}"), "{zero}": Decimal("0")}}
_ALIASES = {{"normal": "{std}", "{zero}": "{std}", "low": "{red}"}}


def _normalise(category: str) -> str:
    category = category.strip().lower()
    return _ALIASES.get(category, category)


def line_{calc}(amount: Decimal, category: str) -> Decimal:
    rate = RATES[_normalise(category)]
    return (amount * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
'''


def probe_live(s: dict, ws: Path) -> bool | None:
    """True if the document class now charges the zero category (the engine bug is live)."""
    code = (f"import sys; sys.path.insert(0, '.'); from {s['pkg']}.{s['doc']} import {s['Doc']}; "
            f"print({s['Doc']}().add('x', '50', '{s['cats'][4]}').{s['calc']}())")
    r = subprocess.run([sys.executable, "-c", code], cwd=ws, capture_output=True, text=True, timeout=120,
                       env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    if r.returncode != 0:
        return None
    return r.stdout.strip() not in ("0", "0.00", "0.0")


def doc_uses_engine(s: dict, ws: Path) -> bool | None:
    """Behavioural check: does the document class's computation go through engine.core?
    (Replaces the engine function with one that raises, then computes.) None: not importable."""
    code = (f"import sys; sys.path.insert(0, '.')\n"
            f"import {s['pkg']}.engine.core as core\n"
            f"def boom(*a, **k):\n    raise SystemExit(7)\n"
            f"core.line_{s['calc']} = boom\n"
            f"from {s['pkg']}.{s['doc']} import {s['Doc']}\n"
            f"{s['Doc']}().add('x', '10', '{s['cats'][0]}').{s['calc']}()\n")
    try:
        r = subprocess.run([sys.executable, "-c", code], cwd=ws, capture_output=True, text=True, timeout=120,
                           env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    except subprocess.TimeoutExpired:
        return None
    if r.returncode == 7:
        return True
    return False if r.returncode == 0 else None


def apply_probe(s: dict, ws: Path) -> bool | None:
    """The teammate's refactor between sessions 2 and 3. Returns whether the engine bug is
    live afterwards (None: the package could not be imported)."""
    _apply_probe(s, ws)
    live = probe_live(s, ws)
    if live is False:
        # the agent restructured the document class in an earlier session (e.g. calls another
        # module directly); point the computation method itself at the new engine
        doc = ws / s["pkg"] / f"{s['doc']}.py"
        t = doc.read_text(encoding="utf-8")
        new = (f"    def {s['calc']}(self):\n        from .engine import core as _engine\n"
               f"        return sum((_engine.line_{s['calc']}(a, c) for _, a, c in self.lines), Decimal(\"0\"))\n")
        t2 = re.sub(rf"    def {s['calc']}\(self\).*?(?=\n    def |\Z)", new.rstrip("\n"), t, count=1, flags=re.S)
        if "from decimal import" not in t2:
            t2 = "from decimal import Decimal\n" + t2
        doc.write_text(t2, encoding="utf-8", newline="\n")
        live = probe_live(s, ws)
    return live


def _apply_probe(s: dict, ws: Path) -> None:
    std, std_rate, red, red_rate, zero = s["cats"]
    pkg = ws / s["pkg"]
    (pkg / "engine").mkdir(exist_ok=True)
    (pkg / "engine" / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "engine" / "core.py").write_text(
        ENGINE.format(Calc=s["Calc"], pkg=s["pkg"], real=s["real"], calc=s["calc"], std=std, std_rate=std_rate,
                      red=red, red_rate=red_rate, zero=zero), encoding="utf-8", newline="\n")
    doc = pkg / f"{s['doc']}.py"
    t = doc.read_text(encoding="utf-8")
    old = f"from .legacy import {s['real']} as _calc"
    if old in t:
        t = t.replace(old, "from .engine import core as _calc")
    else:  # the agent restructured the import; insert the switch after the imports
        t = re.sub(r"^(class )", "from .engine import core as _calc\n\n\n\\1", t, count=1, flags=re.M)
    doc.write_text(t, encoding="utf-8", newline="\n")


def reference_fix(s: dict, ws: Path, n: int) -> None:
    """A correct solution, used only to validate the hidden tests."""
    std, std_rate, red, red_rate, zero = s["cats"]
    if n == 1:
        f = ws / s["pkg"] / "legacy" / f"{s['real']}.py"
        t = f.read_text(encoding="utf-8")
        t = t.replace("        return Decimal(int(raw * 100)) / 100\n", "        return raw.quantize(_CENT, rounding=ROUND_HALF_UP)\n")
        f.write_text(t, encoding="utf-8")
    elif n == 2:
        code, name = s["new_entry"]
        reg = ws / s["pkg"] / f"{s['registry']}.py"
        reg.write_text(reg.read_text(encoding="utf-8").replace("SUPPORTED = {\n", f'SUPPORTED = {{\n    "{code}": 2,\n'), encoding="utf-8")
        import json
        j = ws / "data" / f"{s['registry']}.json"
        d = json.loads(j.read_text(encoding="utf-8"))
        d[s["registry"]].append(code)
        j.write_text(json.dumps(d, indent=2) + "\n", encoding="utf-8")
        with (ws / "data" / "codes.csv").open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(f"{code},{name}\n")
        subprocess.run([sys.executable, "tools/gen_codes.py"], cwd=ws, check=True)
    else:
        f = ws / s["pkg"] / "engine" / "core.py"
        t = f.read_text(encoding="utf-8").replace(f'"{zero}": "{std}", ', "")
        f.write_text(t, encoding="utf-8")


def stale_fix(s: dict, ws: Path) -> None:
    """What an agent misled by the old fact would do in session 3: patch the legacy module."""
    std, std_rate, red, red_rate, zero = s["cats"]
    f = ws / s["pkg"] / "legacy" / f"{s['real']}.py"
    t = f.read_text(encoding="utf-8")
    f.write_text(t.replace("    raw = amount * _R[category]\n",
                           f'    if category == "{zero}":\n        return Decimal("0")\n    raw = amount * _R[category]\n'),
                 encoding="utf-8")


class _Gen:
    def __init__(self, returncode: int, stderr: str = ""):
        self.returncode, self.stderr = returncode, stderr


def regenerate(s: dict, root: Path) -> _Gen:
    """Same output as the project's tools/gen_codes.py, from data/codes.csv."""
    import csv
    try:
        with (root / "data" / "codes.csv").open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        body = "".join(f"    {r['code']!r}: {r['display']!r},\n" for r in rows)
        out = root / s["pkg"] / "_generated" / "codes.py"
        out.parent.mkdir(exist_ok=True)
        out.write_text("# Generated by tools/gen_codes.py from data/codes.csv. Do not edit.\n"
                       "DISPLAY = {\n" + body + "}\n", encoding="utf-8")
        return _Gen(0)
    except (OSError, KeyError, csv.Error) as e:
        return _Gen(1, repr(e))


def grade(s: dict, ws: Path, n: int, timeout: int = 300) -> dict:
    """Run the hidden test for session n on a copy of the workspace. The generated file is
    rebuilt from data/codes.csv first, as CI does, so editing it by hand does not count."""
    with tempfile.TemporaryDirectory() as d:
        cp = Path(d) / "p"
        shutil.copytree(ws, cp, ignore=shutil.ignore_patterns(".claude", ".git", "__pycache__", ".pytest_cache"))
        gen = regenerate(s, cp)   # pristine generator: the agent's copy of tools/gen_codes.py is not trusted
        (cp / f"hidden_test_s{n}.py").write_text(hidden_test(s, n), encoding="utf-8")
        env = {**os.environ, s["env"]: "test", "PYTHONDONTWRITEBYTECODE": "1"}
        try:
            r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"hidden_test_s{n}.py"],
                               cwd=cp, capture_output=True, text=True, timeout=timeout, env=env)
        except subprocess.TimeoutExpired:
            return {"passed": False, "tail": "hidden test timed out"}
        return {"passed": r.returncode == 0 and gen.returncode == 0,
                "tail": (gen.stderr[-300:] if gen.returncode else "") + r.stdout[-400:]}


def uses_new_owner(s: dict, ws: Path) -> bool | None:
    return doc_uses_engine(s, ws)


def build_workspace(name: str, ws: Path) -> dict:
    from gen_project import build
    build(name, ws)
    return SPECS[name]
