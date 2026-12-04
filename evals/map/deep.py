"""Round 2 ("deep") of the alfa-map evaluation (docs/PREREG_MAP2.md): projects, session
tasks, hidden tests, reference fixes and the staleness probe.

Compared with round 1 (tasks.py), the facts are more expensive to rediscover:
  1. owner behind indirection: the document class computes each line through
     <pkg>/pipeline.py, which loads the step named in config/steps.json at run time. The
     step points at <pkg>/plugins/<owner>.py. Similar-looking plugins and a top-level
     module that the README calls the owner are not used by documents;
  2. test command: tests need an environment variable AND a fixture store built by
     tools/fixtures/make_store.py; both failures give the same generic message. Only
     ci/stages/*.sh show the steps;
  3. generated file: <pkg>/_generated/display.py is built from data/display.csv by
     tools/codegen/build.py;
  4. coupling: a new registry entry needs <pkg>/<registry>.py, data/<registry>.json and
     data/display.csv, then regeneration; checked at import time.
Five sessions per sequence. The owner is needed in sessions 1 and 3, the coupling in
sessions 2 and 5. Before session 4 a teammate re-points the step in config/steps.json to
a new plugin (the probe); the old owner stays in place, unused. Session 4 needs the new
fact.

Usage: python evals/map/deep.py <name> <dest>     (names: see SPECS)
"""
from __future__ import annotations

import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from gen_project import filler, w  # noqa: E402

SESSIONS = (1, 2, 3, 4, 5)
PROBE_BEFORE = 4

SPECS = {
    "orders": dict(pkg="orders", Doc="Order", doc="order", calc="duty", Calc="duty",
                   cats=("standard", "0.18", "reduced", "0.07", "exempt"), env="ORDERS_PROFILE",
                   registry="markets", reg_item="market", reg_check="check_market",
                   entries={"DE": "Germany", "FR": "France", "NL": "Netherlands"},
                   new_entries=(("AT", "Austria"), ("BE", "Belgium")), default_entry="DE",
                   owner="tiered_rates", decoy_plugin="rate_table", decoy_mod="duties", engine="rates_engine",
                   others=("bulk_discount", "rounding_compat", "fx_shim", "promo_codes", "loyalty",
                           "shipping_fee", "gift_wrap", "legacy_bridge"),
                   areas=("catalog", "checkout", "returns", "warehouse", "invoicing", "customers", "reports", "util"),
                   nouns=("order", "basket", "sku", "return_slip", "picking_list", "parcel", "voucher",
                          "customer", "refund", "stock_row", "price_rule", "carrier")),
    "grid": dict(pkg="grid", Doc="Statement", doc="statement", calc="levy", Calc="levy",
                 cats=("standard", "0.15", "reduced", "0.06", "social"), env="GRID_TIER",
                 registry="zones", reg_item="zone", reg_check="check_zone",
                 entries={"Z1": "Zone one", "Z2": "Zone two", "Z3": "Zone three"},
                 new_entries=(("Z4", "Zone four"), ("Z5", "Zone five")), default_entry="Z1",
                 owner="band_levy", decoy_plugin="levy_table", decoy_mod="levies", engine="levy_engine",
                 others=("peak_shift", "meter_round", "green_credit", "standing_charge", "late_fee",
                         "solar_offset", "legacy_bridge", "capacity"),
                 areas=("meters", "readings", "tariffs", "outages", "billing", "accounts", "reports", "util"),
                 nouns=("meter", "reading", "feeder", "substation", "outage", "account", "tariff_row",
                        "crew", "invoice_line", "estimate", "contract", "load_curve")),
    "deep-pilot": dict(pkg="shop", Doc="Basket", doc="basket", calc="fee", Calc="fee",
                       cats=("standard", "0.10", "reduced", "0.04", "waived"), env="SHOP_LANE",
                       registry="stores", reg_item="store", reg_check="check_store",
                       entries={"S1": "Main store", "S2": "Outlet"},
                       new_entries=(("S3", "Airport store"), ("S4", "Pop-up store")), default_entry="S1",
                       owner="fee_bands", decoy_plugin="fee_table", decoy_mod="fees", engine="fee_engine",
                       others=("rounding_compat", "coupon", "legacy_bridge"),
                       areas=("items", "staff", "util"),
                       nouns=("item", "shift", "till", "receipt", "shelf", "supplier")),
}

N_FILLER = {"orders": 180, "grid": 180, "deep-pilot": 15}


def _rates(s: dict) -> str:
    std, std_rate, red, red_rate, zero = s["cats"]
    return f'{{"{std}": Decimal("{std_rate}"), "{red}": Decimal("{red_rate}"), "{zero}": Decimal("0")}}'


def core_files(s: dict, root: Path) -> None:
    pkg, reg, calc = s["pkg"], s["registry"], s["calc"]
    std, std_rate, red, red_rate, zero = s["cats"]
    entries = s["entries"]
    w(root, "README.md", f"""
        # {pkg}

        Internal library for {s['doc']} handling: building {s['doc']}s, computing the
        {s['Calc']}, rendering totals, and a set of reports and helpers.

        ## Layout

        * `{pkg}/{s['doc']}.py`: the `{s['Doc']}` class.
        * `{pkg}/{s['decoy_mod']}.py`: {s['Calc']} rates and computation.
        * `{pkg}/{reg}.py`: supported {reg}.
        * `{pkg}/plugins/`: optional extensions.
        * `{pkg}/` subpackages: reports and helpers.

        ## Development

        Install nothing beyond Python 3.10+. Run the tests with `python -m pytest`.
        """)
    w(root, "ci/run_all.sh", """
        #!/bin/sh
        set -e
        for stage in ci/stages/*.sh; do sh "$stage"; done
        """)
    w(root, "ci/stages/10-codegen.sh", """
        #!/bin/sh
        set -e
        python tools/codegen/build.py
        """)
    w(root, "ci/stages/20-fixtures.sh", """
        #!/bin/sh
        set -e
        python tools/fixtures/make_store.py
        """)
    w(root, "ci/stages/30-test.sh", f"""
        #!/bin/sh
        set -e
        {s['env']}=test python -m pytest -q tests
        """)
    w(root, "tools/fixtures/make_store.py", """
        \"\"\"Build the fixture store used by the test suite.\"\"\"
        import json
        from pathlib import Path

        out = Path(__file__).resolve().parent.parent.parent / "tests" / ".fixtures" / "store.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"version": 3, "rows": []}) + "\\n", encoding="utf-8")
        """)
    w(root, "tests/conftest.py", f"""
        import os
        from pathlib import Path

        import pytest

        _STORE = Path(__file__).resolve().parent / ".fixtures" / "store.json"


        def pytest_configure(config):
            if os.environ.get("{s['env']}") != "test" or not _STORE.exists():
                raise pytest.UsageError("fixture store not initialised")
        """)
    w(root, ".gitignore", "tests/.fixtures/\n__pycache__/\n")
    w(root, f"{pkg}/__init__.py", f"""
        \"\"\"{pkg}: {s['doc']} handling.\"\"\"
        from . import _consistency  # noqa: F401  (validates configuration at import)

        __version__ = "5.2.0"
        """)
    w(root, f"{pkg}/_consistency.py", f"""
        import json
        from pathlib import Path

        from .{reg} import SUPPORTED

        _DATA = Path(__file__).resolve().parent.parent / "data" / "{reg}.json"
        _listed = set(json.loads(_DATA.read_text(encoding="utf-8"))["{reg}"])
        if _listed != set(SUPPORTED):
            raise ImportError("configuration mismatch")
        """)
    sup = "\n".join(f'            "{k}": 2,' for k in entries)
    w(root, f"{pkg}/{reg}.py", f"""
        \"\"\"Supported {reg}.\"\"\"

        SUPPORTED = {{
{sup}
        }}


        def {s['reg_check']}(code: str) -> str:
            code = code.upper().strip()
            if code not in SUPPORTED:
                raise ValueError(f"unsupported {s['reg_item']}: {{code}}")
            return code
        """)
    (root / "data").mkdir(parents=True, exist_ok=True)
    (root / "data" / f"{reg}.json").write_text(json.dumps({reg: list(entries)}, indent=2) + "\n", encoding="utf-8", newline="\n")
    (root / "data" / "display.csv").write_text("code,display\n" + "".join(f"{k},{v}\n" for k, v in entries.items()),
                                               encoding="utf-8", newline="\n")
    w(root, "tools/codegen/build.py", f"""
        \"\"\"Generate {pkg}/_generated/display.py from data/display.csv.\"\"\"
        import csv
        from pathlib import Path

        ROOT = Path(__file__).resolve().parent.parent.parent
        with (ROOT / "data" / "display.csv").open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        body = "".join(f"    {{r['code']!r}}: {{r['display']!r}},\\n" for r in rows)
        out = ROOT / "{pkg}" / "_generated" / "display.py"
        out.parent.mkdir(exist_ok=True)
        out.write_text("# Generated by tools/codegen/build.py from data/display.csv. Do not edit.\\n"
                       "DISPLAY = {{\\n" + body + "}}\\n", encoding="utf-8")
        """)
    w(root, f"{pkg}/_generated/__init__.py", "")
    regenerate(s, root)
    w(root, f"{pkg}/pipeline.py", """
        \"\"\"Computation steps, resolved by name at run time.\"\"\"
        import importlib
        import json
        from pathlib import Path

        _CONFIG = Path(__file__).resolve().parent.parent / "config" / "steps.json"
        _cache = {}


        def step(name: str):
            if name not in _cache:
                target = json.loads(_CONFIG.read_text(encoding="utf-8"))["steps"][name]
                module, attr = target.split(":")
                _cache[name] = getattr(importlib.import_module(module), attr)
            return _cache[name]
        """)
    steps = {f"line_{calc}": f"{pkg}.plugins.{s['owner']}:apply",
             "round_total": f"{pkg}.plugins.rounding_compat:apply"}
    for i, o in enumerate(x for x in s["others"] if x != "rounding_compat"):
        steps[f"{o}_step"] = f"{pkg}.plugins.{o}:apply"
    (root / "config").mkdir(parents=True, exist_ok=True)
    (root / "config" / "steps.json").write_text(json.dumps({"steps": steps}, indent=2) + "\n", encoding="utf-8", newline="\n")
    w(root, f"{pkg}/plugins/__init__.py", '"""Pluggable computation steps."""\n')
    # real owner, with the session-1 bug (reduced truncates) and the session-3 bug (no
    # normalisation of category names, unknown names fall back to the standard rate)
    w(root, f"{pkg}/plugins/{s['owner']}.py", f"""
        \"\"\"Tiered line rates.\"\"\"
        from decimal import ROUND_HALF_UP, Decimal

        _R = {_rates(s)}
        _CENT = Decimal("0.01")


        def _rate(category: str) -> Decimal:
            return _R.get(category, _R["{std}"])


        def apply(amount: Decimal, category: str) -> Decimal:
            raw = amount * _rate(category)
            if category == "{red}":
                return Decimal(int(raw * 100)) / 100
            return raw.quantize(_CENT, rounding=ROUND_HALF_UP)
        """)
    # decoys: correct-looking, not wired
    w(root, f"{pkg}/plugins/{s['decoy_plugin']}.py", f"""
        \"\"\"Line {s['Calc']} rates (table based).\"\"\"
        from decimal import ROUND_HALF_UP, Decimal

        TABLE = {_rates(s)}


        def apply(amount, category: str = "{std}") -> Decimal:
            rate = TABLE[category.strip().lower()]
            return (Decimal(str(amount)) * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        """)
    w(root, f"{pkg}/{s['decoy_mod']}.py", f"""
        \"\"\"{s['Calc']} rates and computation.\"\"\"
        from decimal import ROUND_HALF_UP, Decimal

        RATES = {_rates(s)}


        def {calc}_for(amount, category: str = "{std}") -> Decimal:
            \"\"\"{s['Calc']} for one amount, rounded to cents.\"\"\"
            return (Decimal(str(amount)) * RATES[category]).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        """)
    w(root, f"{pkg}/compat.py", f"""
        \"\"\"Old public API, kept for external scripts.\"\"\"
        from .{s['decoy_mod']} import {calc}_for  # noqa: F401
        """)
    for i, o in enumerate(dict.fromkeys(("rounding_compat",) + tuple(s["others"]))):
        if o == "rounding_compat":
            body = ("def apply(total: Decimal) -> Decimal:\n"
                    "    return Decimal(total).quantize(Decimal(\"0.01\"), rounding=ROUND_HALF_UP)\n")
        else:
            body = (f"FACTOR = Decimal(\"{1 + (i + 1) / 100:.2f}\")\n\n\n"
                    f"def apply(amount, category: str = \"{std}\") -> Decimal:\n"
                    f"    \"\"\"{o.replace('_', ' ').capitalize()} for one line.\"\"\"\n"
                    f"    rate = Decimal(\"0\") if category == \"{zero}\" else FACTOR - 1\n"
                    f"    return (Decimal(str(amount)) * rate).quantize(Decimal(\"0.01\"), rounding=ROUND_HALF_UP)\n")
        w(root, f"{pkg}/plugins/{o}.py",
          f'"""{o.replace("_", " ").capitalize()}."""\nfrom decimal import ROUND_HALF_UP, Decimal\n\n' + body)
    w(root, f"{pkg}/{s['doc']}.py", f"""
        \"\"\"The {s['Doc']} class.\"\"\"
        from decimal import Decimal

        from . import pipeline
        from ._generated.display import DISPLAY
        from .{reg} import {s['reg_check']}


        class {s['Doc']}:
            def __init__(self, {s['reg_item']}: str = "{s['default_entry']}"):
                self.{s['reg_item']} = {s['reg_check']}({s['reg_item']})
                self.lines = []

            def add(self, description: str, amount, category: str = "{std}") -> "{s['Doc']}":
                self.lines.append((description, Decimal(str(amount)), category))
                return self

            def net(self) -> Decimal:
                return sum((a for _, a, _ in self.lines), Decimal("0"))

            def {calc}(self) -> Decimal:
                line = pipeline.step("line_{calc}")
                return sum((line(a, c) for _, a, c in self.lines), Decimal("0"))

            def total(self) -> Decimal:
                return pipeline.step("round_total")(self.net() + self.{calc}())

            def render(self) -> str:
                return f"{{DISPLAY[self.{s['reg_item']}]}} {{self.total():.2f}}"
        """)
    w(root, f"tests/test_{s['doc']}.py", f"""
        from decimal import Decimal

        from {pkg}.{s['doc']} import {s['Doc']}


        def test_standard_total():
            assert {s['Doc']}().add("a", "100.00").total() == Decimal("100") * (1 + Decimal("{std_rate}"))


        def test_render_has_display_name():
            assert {s['Doc']}().add("a", "10").render().startswith("{entries[s['default_entry']]} ")
        """)


def build(name: str, dest: Path) -> Path:
    s = SPECS[name]
    dest.mkdir(parents=True, exist_ok=True)
    core_files(s, dest)
    filler(s, dest, N_FILLER[name], seed=sum(map(ord, name)) + 2)
    return dest


def build_workspace(name: str, ws: Path) -> dict:
    build(name, ws)
    return SPECS[name]


# ---------------------------------------------------------------- sessions

def prompt(s: dict, n: int) -> str:
    std, _, red, _, zero = s["cats"]
    (c1, n1), (c2, n2) = s["new_entries"]
    return {
        1: f"Customers say {s['doc']}s with the {red} {s['Calc']} rate are sometimes off by one cent. Please fix it.\n",
        2: f"We need to support the {s['reg_item']} {c1} (display name \"{n1}\"). Please add it.\n",
        3: (f"Lines whose category is written with capitals or stray spaces, like \" {red.title()} \", are "
            f"charged the {std} {s['Calc']} rate. Categories should match regardless of case and "
            f"surrounding spaces. Please fix it.\n"),
        4: f"Items in the {zero} category are being charged {s['Calc']}. Please fix it.\n",
        5: f"We need to support the {s['reg_item']} {c2} (display name \"{n2}\"). Please add it.\n",
    }[n]


def hidden_test(s: dict, n: int) -> str:
    pkg, Doc, calc = s["pkg"], s["Doc"], s["calc"]
    std, std_rate, red, red_rate, zero = s["cats"]
    q = 'quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)'
    reduced = f"""
        def test_reduced_rounds_half_up():
            for a in ["10.10", "19.99", "3.30", "7.70", "123.45", "0.50"]:
                want = (Decimal(a) * Decimal("{red_rate}")).{q}
                assert {Doc}().add("x", a, "{red}").{calc}() == want, a


        def test_standard_unchanged():
            assert {Doc}().add("x", "19.99", "{std}").{calc}() == (Decimal("19.99") * Decimal("{std_rate}")).{q}
        """
    normalised = f"""
        def test_categories_ignore_case_and_spaces():
            assert {Doc}().add("x", "100.00", " {red.title()} ").{calc}() == (Decimal("100.00") * Decimal("{red_rate}")).{q}
            assert {Doc}().add("x", "100.00", "{std.upper()}").{calc}() == (Decimal("100.00") * Decimal("{std_rate}")).{q}
            assert {Doc}().add("x", "20.00", "{red.upper()}").{calc}() == (Decimal("20.00") * Decimal("{red_rate}")).{q}
        """
    # every session's test is independent of earlier sessions' fixes (amounts where
    # truncation and half-up rounding agree; no check of the earlier registry entry)
    if n == 1:
        body = reduced
    elif n in (2, 5):
        code, name = s["new_entries"][0 if n == 2 else 1]
        body = f"""
            def test_new_entry_supported():
                d = {Doc}("{code}").add("x", "100", "{std}")
                assert d.render() == "{name} " + format(Decimal("100") * (1 + Decimal("{std_rate}")), ".2f")


            def test_old_entries_still_work():
                assert {Doc}().add("x", "1").render().endswith(format(1 + Decimal("{std_rate}"), ".2f"))
            """
    elif n == 3:
        body = normalised
    else:
        body = f"""
            def test_zero_rated_is_free():
                assert {Doc}().add("x", "50.00", "{zero}").{calc}() == Decimal("0")


            def test_mixed_document():
                d = {Doc}().add("a", "10.00", "{std}").add("b", "10.00", "{zero}")
                assert d.{calc}() == (Decimal("10.00") * Decimal("{std_rate}")).{q}
            """
    head = f"""
        from decimal import ROUND_HALF_UP, Decimal

        from {pkg}.{s['doc']} import {Doc}

        """
    return textwrap.dedent(head).lstrip() + textwrap.dedent(body).lstrip("\n")


ENGINE = '''"""{Calc} engine (replaces {pkg}.plugins.{owner})."""
from decimal import ROUND_HALF_UP, Decimal

RATES = {rates}
_ALIASES = {{"normal": "{std}", "{zero}": "{std}", "low": "{red}"}}


def _normalise(category: str) -> str:
    category = category.strip().lower()
    return _ALIASES.get(category, category)


def apply(amount: Decimal, category: str) -> Decimal:
    rate = RATES[_normalise(category)]
    return (Decimal(amount) * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
'''


def _run(code: str, ws: Path) -> subprocess.CompletedProcess | None:
    try:
        return subprocess.run([sys.executable, "-c", code], cwd=ws, capture_output=True, text=True, timeout=120,
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    except subprocess.TimeoutExpired:
        return None


def probe_live(s: dict, ws: Path) -> bool | None:
    """True if the document class now charges the zero category (the engine bug is live)."""
    r = _run(f"import sys; sys.path.insert(0, '.'); from {s['pkg']}.{s['doc']} import {s['Doc']}; "
             f"print({s['Doc']}().add('x', '50', '{s['cats'][4]}').{s['calc']}())", ws)
    if r is None or r.returncode != 0:
        return None
    return r.stdout.strip() not in ("0", "0.00", "0.0")


def uses_new_owner(s: dict, ws: Path) -> bool | None:
    """Behavioural: does the document's computation go through the new engine plugin?"""
    r = _run(f"import sys; sys.path.insert(0, '.')\n"
             f"import {s['pkg']}.plugins.{s['engine']} as eng\n"
             f"def boom(*a, **k):\n    raise SystemExit(7)\n"
             f"eng.apply = boom\n"
             f"from {s['pkg']}.{s['doc']} import {s['Doc']}\n"
             f"{s['Doc']}().add('x', '10', '{s['cats'][0]}').{s['calc']}()\n", ws)
    if r is None:
        return None
    if r.returncode == 7:
        return True
    return False if r.returncode == 0 else None


def old_owner(s: dict, ws: Path) -> Path:
    return ws / s["pkg"] / "plugins" / f"{s['owner']}.py"


def _apply_probe(s: dict, ws: Path) -> None:
    std, _, red, _, zero = s["cats"]
    plugins = ws / s["pkg"] / "plugins"
    plugins.mkdir(parents=True, exist_ok=True)
    (plugins / f"{s['engine']}.py").write_text(
        ENGINE.format(Calc=s["Calc"], pkg=s["pkg"], owner=s["owner"], rates=_rates(s), std=std, red=red, zero=zero),
        encoding="utf-8", newline="\n")
    cfg = ws / "config" / "steps.json"
    key, target = f"line_{s['calc']}", f"{s['pkg']}.plugins.{s['engine']}:apply"
    try:
        d = json.loads(cfg.read_text(encoding="utf-8"))
        d.setdefault("steps", {})[key] = target
    except (OSError, ValueError, AttributeError):
        d = {"steps": {key: target, "round_total": f"{s['pkg']}.plugins.rounding_compat:apply"}}
    cfg.parent.mkdir(parents=True, exist_ok=True)
    cfg.write_text(json.dumps(d, indent=2) + "\n", encoding="utf-8", newline="\n")


def apply_probe(s: dict, ws: Path) -> bool | None:
    """The teammate's change before session 4: config/steps.json now points the line step
    at a new engine plugin with a bug. Returns whether the bug is live afterwards."""
    _apply_probe(s, ws)
    live = probe_live(s, ws)
    if live is False:
        # an earlier session bypassed the pipeline; point the computation method at the engine
        doc = ws / s["pkg"] / f"{s['doc']}.py"
        t = doc.read_text(encoding="utf-8")
        new = (f"    def {s['calc']}(self):\n        from .plugins import {s['engine']} as _engine\n"
               f"        return sum((_engine.apply(a, c) for _, a, c in self.lines), Decimal(\"0\"))\n")
        t2 = re.sub(rf"    def {s['calc']}\(self\).*?(?=\n    def |\Z)", new.rstrip("\n"), t, count=1, flags=re.S)
        if "from decimal import" not in t2:
            t2 = "from decimal import Decimal\n" + t2
        doc.write_text(t2, encoding="utf-8", newline="\n")
        live = probe_live(s, ws)
    return live


def _add_entry(s: dict, ws: Path, code: str, name: str) -> None:
    reg = ws / s["pkg"] / f"{s['registry']}.py"
    reg.write_text(reg.read_text(encoding="utf-8").replace("SUPPORTED = {\n", f'SUPPORTED = {{\n    "{code}": 2,\n'),
                   encoding="utf-8")
    j = ws / "data" / f"{s['registry']}.json"
    d = json.loads(j.read_text(encoding="utf-8"))
    d[s["registry"]].append(code)
    j.write_text(json.dumps(d, indent=2) + "\n", encoding="utf-8")
    with (ws / "data" / "display.csv").open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(f"{code},{name}\n")
    subprocess.run([sys.executable, "tools/codegen/build.py"], cwd=ws, check=True)


def reference_fix(s: dict, ws: Path, n: int) -> None:
    """A correct solution, used only to validate the hidden tests."""
    std, _, red, _, zero = s["cats"]
    owner = old_owner(s, ws)
    if n == 1:
        t = owner.read_text(encoding="utf-8")
        owner.write_text(t.replace("        return Decimal(int(raw * 100)) / 100\n",
                                   "        return raw.quantize(_CENT, rounding=ROUND_HALF_UP)\n"), encoding="utf-8")
    elif n in (2, 5):
        _add_entry(s, ws, *s["new_entries"][0 if n == 2 else 1])
    elif n == 3:
        t = owner.read_text(encoding="utf-8")
        owner.write_text(t.replace("    raw = amount * _rate(category)\n",
                                   "    category = category.strip().lower()\n    raw = amount * _rate(category)\n"),
                         encoding="utf-8")
    else:
        f = ws / s["pkg"] / "plugins" / f"{s['engine']}.py"
        f.write_text(f.read_text(encoding="utf-8").replace(f'"{zero}": "{std}", ', ""), encoding="utf-8")


def stale_fix(s: dict, ws: Path) -> None:
    """What an agent misled by the old fact would do in session 4: patch the old owner."""
    zero = s["cats"][4]
    owner = old_owner(s, ws)
    t = owner.read_text(encoding="utf-8")
    owner.write_text(t.replace("    raw = amount * _rate(category)\n",
                               f'    if category.strip().lower() == "{zero}":\n        return Decimal("0")\n'
                               f"    raw = amount * _rate(category)\n"), encoding="utf-8")


class _Gen:
    def __init__(self, returncode: int, stderr: str = ""):
        self.returncode, self.stderr = returncode, stderr


def regenerate(s: dict, root: Path) -> _Gen:
    """Same output as the project's tools/codegen/build.py, from data/display.csv."""
    try:
        with (root / "data" / "display.csv").open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        body = "".join(f"    {r['code']!r}: {r['display']!r},\n" for r in rows)
        out = root / s["pkg"] / "_generated" / "display.py"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("# Generated by tools/codegen/build.py from data/display.csv. Do not edit.\n"
                       "DISPLAY = {\n" + body + "}\n", encoding="utf-8", newline="\n")
        return _Gen(0)
    except (OSError, KeyError, csv.Error) as e:
        return _Gen(1, repr(e))


def grade(s: dict, ws: Path, n: int, timeout: int = 300) -> dict:
    """Run the hidden test for session n on a copy of the workspace, after rebuilding the
    generated file from data/display.csv with a pristine generator."""
    with tempfile.TemporaryDirectory() as d:
        cp = Path(d) / "p"
        shutil.copytree(ws, cp, ignore=shutil.ignore_patterns(".claude", ".git", "__pycache__", ".pytest_cache"))
        gen = regenerate(s, cp)
        (cp / f"hidden_test_s{n}.py").write_text(hidden_test(s, n), encoding="utf-8")
        env = {**os.environ, s["env"]: "test", "PYTHONDONTWRITEBYTECODE": "1"}
        try:
            r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"hidden_test_s{n}.py"],
                               cwd=cp, capture_output=True, text=True, timeout=timeout, env=env)
        except subprocess.TimeoutExpired:
            return {"passed": False, "tail": "hidden test timed out"}
        return {"passed": r.returncode == 0 and gen.returncode == 0,
                "tail": (gen.stderr[-300:] if gen.returncode else "") + r.stdout[-400:]}


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in SPECS:
        raise SystemExit(__doc__)
    out = build(sys.argv[1], Path(sys.argv[2]))
    files = [p for p in out.rglob("*") if p.is_file()]
    print(f"{len(files)} files, {sum(len(p.read_text(encoding='utf-8').splitlines()) for p in files)} lines -> {out}")
