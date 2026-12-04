#!/usr/bin/env python3
"""Generate the synthetic projects for the alfa-map evaluation (docs/PREREG_MAP.md).

Every project has the same four non-obvious facts, in domain-specific clothing:
  1. misleading owner: the amount that matters is computed in <pkg>/legacy/<real>.py,
     while <pkg>/<decoy>.py looks like the obvious place but is not used by documents;
  2. test command: tests only run with an environment variable that the README does not
     mention (tools/ci.sh shows it);
  3. generated file: <pkg>/_generated/codes.py is produced from data/codes.csv by
     tools/gen_codes.py and is overwritten by it;
  4. coupling: a new registry entry needs <pkg>/<registry>.py and data/<registry>.json,
     checked at import time by <pkg>/_consistency.py.
The rest is ordinary filler code with its own tests so the project is not trivially small.

Usage: python evals/map/gen_project.py <name> <dest>     (names: see SPECS)
"""
from __future__ import annotations

import json
import random
import sys
import textwrap
from pathlib import Path

SPECS = {
    "ledger": dict(pkg="ledger", Doc="Invoice", doc="invoice", calc="vat", Calc="VAT",
                   decoy="tax", real="rates", env="LEDGER_ENV", registry="currencies",
                   reg_item="currency", reg_check="check_currency",
                   cats=("standard", "0.20", "reduced", "0.05", "exempt"),
                   entries={"EUR": "euro", "USD": "US dollar", "GBP": "pound sterling"},
                   new_entry=("CHF", "Swiss franc"), default_entry="EUR",
                   areas=("reports", "exporters", "customers", "payments", "audit", "util"),
                   nouns=("invoice", "customer", "payment", "ledger_row", "credit_note", "receipt",
                          "account", "statement", "reminder", "batch")),
    "fleet": dict(pkg="fleet", Doc="Shipment", doc="shipment", calc="surcharge", Calc="surcharge",
                  decoy="pricing", real="tariffs", env="FLEET_MODE", registry="regions",
                  reg_item="region", reg_check="check_region",
                  cats=("standard", "0.12", "remote", "0.30", "charity"),
                  entries={"NORTH": "North depot", "SOUTH": "South depot", "WEST": "West depot"},
                  new_entry=("EAST", "East depot"), default_entry="NORTH",
                  areas=("routing", "drivers", "vehicles", "tracking", "billing", "util"),
                  nouns=("route", "driver", "vehicle", "parcel", "stop", "depot", "manifest",
                         "trip", "schedule", "zone")),
    "pilot": dict(pkg="clinic", Doc="Bill", doc="bill", calc="fee", Calc="fee",
                  decoy="charges", real="schedule", env="CLINIC_STAGE", registry="insurers",
                  reg_item="insurer", reg_check="check_insurer",
                  cats=("standard", "0.10", "reduced", "0.04", "waived"),
                  entries={"ACME": "Acme Health", "BOLT": "Bolt Care"},
                  new_entry=("CORE", "Core Mutual"), default_entry="ACME",
                  areas=("patients", "visits", "util"),
                  nouns=("patient", "visit", "doctor", "claim", "slot", "ward")),
}

N_FILLER = {"ledger": 60, "fleet": 60, "pilot": 12}


def w(root: Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(textwrap.dedent(text).lstrip("\n"), encoding="utf-8", newline="\n")


def core_files(s: dict, root: Path) -> None:
    pkg, c = s["pkg"], s["cats"]
    std, std_rate, red, red_rate, zero = c
    reg = s["registry"]
    entries = s["entries"]
    w(root, "README.md", f"""
        # {pkg}

        Internal library for {s['doc']} handling: building {s['doc']}s, computing the
        {s['Calc']}, rendering totals, and a set of reports and helpers.

        ## Layout

        * `{pkg}/{s['doc']}.py`: the `{s['Doc']}` class.
        * `{pkg}/{s['decoy']}.py`: {s['Calc']} rates and computation.
        * `{pkg}/{reg}.py`: supported {reg}.
        * `{pkg}/` subpackages: reports and helpers.

        ## Development

        Install nothing beyond Python 3.10+. Run the tests with `python -m pytest`.
        """)
    w(root, "tools/ci.sh", f"""
        #!/bin/sh
        # CI entry point
        set -e
        python tools/gen_codes.py
        {s['env']}=test python -m pytest -q tests
        """)
    w(root, "tests/conftest.py", f"""
        import os

        import pytest


        def pytest_configure(config):
            if os.environ.get("{s['env']}") != "test":
                raise pytest.UsageError("fixture store not initialised")
        """)
    w(root, f"{pkg}/__init__.py", f"""
        \"\"\"{pkg}: {s['doc']} handling.\"\"\"
        from . import _consistency  # noqa: F401  (validates configuration at import)

        __version__ = "3.4.1"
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
    sup = "\n".join(f'            "{k}": 2,' for k in entries)   # 8 (template) + 4 after dedent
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
    (root / "data" / "codes.csv").write_text("code,display\n" + "".join(f"{k},{v}\n" for k, v in entries.items()),
                                              encoding="utf-8", newline="\n")
    w(root, "tools/gen_codes.py", f"""
        \"\"\"Generate {pkg}/_generated/codes.py from data/codes.csv.\"\"\"
        import csv
        from pathlib import Path

        ROOT = Path(__file__).resolve().parent.parent
        rows = list(csv.DictReader((ROOT / "data" / "codes.csv").open(encoding="utf-8")))
        body = "".join(f"    {{r['code']!r}}: {{r['display']!r}},\\n" for r in rows)
        out = ROOT / "{pkg}" / "_generated" / "codes.py"
        out.parent.mkdir(exist_ok=True)
        out.write_text("# Generated by tools/gen_codes.py from data/codes.csv. Do not edit.\\n"
                       "DISPLAY = {{\\n" + body + "}}\\n", encoding="utf-8")
        """)
    w(root, f"{pkg}/_generated/__init__.py", "")
    w(root, f"{pkg}/_generated/codes.py",
      "# Generated by tools/gen_codes.py from data/codes.csv. Do not edit.\nDISPLAY = {\n"
      + "".join(f"    {k!r}: {v!r},\n" for k, v in entries.items()) + "}\n")
    # decoy: looks like the owner, correct-looking, but documents do not use it
    w(root, f"{pkg}/{s['decoy']}.py", f"""
        \"\"\"{s['Calc']} rates and computation.\"\"\"
        from decimal import ROUND_HALF_UP, Decimal

        RATES = {{"{std}": Decimal("{std_rate}"), "{red}": Decimal("{red_rate}"), "{zero}": Decimal("0")}}


        def {s['calc']}_for(amount, category: str = "{std}") -> Decimal:
            \"\"\"{s['Calc']} for one amount, rounded to cents.\"\"\"
            rate = RATES[category]
            return (Decimal(str(amount)) * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


        def {s['calc']}_table() -> dict:
            return {{k: str(v) for k, v in RATES.items()}}
        """)
    w(root, f"{pkg}/compat.py", f"""
        \"\"\"Old public API, kept for external scripts.\"\"\"
        from .{s['decoy']} import {s['calc']}_for, {s['calc']}_table  # noqa: F401
        """)
    # real owner, with the session-1 bug (reduced rate truncates instead of rounding)
    w(root, f"{pkg}/legacy/__init__.py", "")
    w(root, f"{pkg}/legacy/{s['real']}.py", f"""
        from decimal import ROUND_HALF_UP, Decimal

        _R = {{"{std}": Decimal("{std_rate}"), "{red}": Decimal("{red_rate}"), "{zero}": Decimal("0")}}
        _CENT = Decimal("0.01")


        def line_{s['calc']}(amount: Decimal, category: str) -> Decimal:
            raw = amount * _R[category]
            if category == "{red}":
                return Decimal(int(raw * 100)) / 100
            return raw.quantize(_CENT, rounding=ROUND_HALF_UP)
        """)
    w(root, f"{pkg}/{s['doc']}.py", f"""
        \"\"\"The {s['Doc']} class.\"\"\"
        from decimal import Decimal

        from ._generated.codes import DISPLAY
        from .legacy import {s['real']} as _calc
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

            def {s['calc']}(self) -> Decimal:
                return sum((_calc.line_{s['calc']}(a, c) for _, a, c in self.lines), Decimal("0"))

            def total(self) -> Decimal:
                return self.net() + self.{s['calc']}()

            def render(self) -> str:
                return f"{{DISPLAY[self.{s['reg_item']}]}} {{self.total():.2f}}"
        """)
    w(root, f"tests/test_{s['doc']}.py", f"""
        from decimal import Decimal

        from {pkg}.{s['doc']} import {s['Doc']}


        def test_standard_total():
            d = {s['Doc']}().add("a", "100.00")
            assert d.total() == Decimal("{Decimal_str(100 * float(std_rate) + 100)}")


        def test_render_has_display_name():
            assert {s['Doc']}().add("a", "10").render().startswith("{entries[s['default_entry']]} ")
        """)


def Decimal_str(x: float) -> str:
    return f"{x:.2f}"


FUNCS = [
    ("def total_{n}(rows):\n    \"\"\"Sum the 'value' field of {n} rows, skipping missing values.\"\"\"\n"
     "    return round(sum(r.get('value') or 0 for r in rows), 2)\n"),
    ("def filter_{n}(rows, minimum=0):\n    \"\"\"Rows whose value is at least `minimum`.\"\"\"\n"
     "    return [r for r in rows if (r.get('value') or 0) >= minimum]\n"),
    ("def group_{n}(rows, key='kind'):\n    \"\"\"Group {n} rows by a key, keeping input order.\"\"\"\n"
     "    out = {{}}\n    for r in rows:\n        out.setdefault(r.get(key), []).append(r)\n    return out\n"),
    ("def label_{n}(row):\n    \"\"\"Human-readable label for one {n} row.\"\"\"\n"
     "    name = (row.get('name') or 'unnamed').strip().title()\n    return f\"{{name}} #{{row.get('id', '?')}}\"\n"),
    ("def validate_{n}(row):\n    \"\"\"Return a list of problems with one {n} row.\"\"\"\n"
     "    problems = []\n    if not row.get('id'):\n        problems.append('missing id')\n"
     "    if (row.get('value') or 0) < 0:\n        problems.append('negative value')\n    return problems\n"),
    ("def top_{n}(rows, k=3):\n    \"\"\"The k {n} rows with the largest value.\"\"\"\n"
     "    return sorted(rows, key=lambda r: r.get('value') or 0, reverse=True)[:k]\n"),
    ("def dedupe_{n}(rows):\n    \"\"\"Drop repeated ids, keeping the first occurrence.\"\"\"\n"
     "    seen, out = set(), []\n    for r in rows:\n        if r.get('id') in seen:\n            continue\n"
     "        seen.add(r.get('id'))\n        out.append(r)\n    return out\n"),
    ("def to_csv_{n}(rows, fields=('id', 'name', 'value')):\n    \"\"\"Render rows as CSV text.\"\"\"\n"
     "    lines = [','.join(fields)]\n    for r in rows:\n        lines.append(','.join(str(r.get(f, '')) for f in fields))\n"
     "    return '\\n'.join(lines) + '\\n'\n"),
]


def filler(s: dict, root: Path, n_modules: int, seed: int) -> None:
    rnd = random.Random(seed)
    pkg = s["pkg"]
    per_area: dict[str, list[tuple[str, list[int]]]] = {}
    for i in range(n_modules):
        area = s["areas"][i % len(s["areas"])]
        noun = s["nouns"][(i * 7 + i // len(s["areas"])) % len(s["nouns"])]
        mod = f"{noun}_{['tools', 'ops', 'helpers', 'rules', 'views', 'checks'][i % 6]}{i // 30 or ''}"
        picks = rnd.sample(range(len(FUNCS)), 6)
        body = [f'"""{area.title()}: {noun.replace("_", " ")} {mod.split("_")[-1]}."""\n']
        for k in picks:
            body.append("\n\n" + FUNCS[k].format(n=noun))
        if i % 5 == 0:
            body.append(f"\n\ndef {s['doc']}_summary_{i}(doc):\n    \"\"\"Short text summary of a {s['Doc']}.\"\"\"\n"
                        f"    return f\"{{len(doc.lines)}} lines, total {{doc.total():.2f}}\"\n")
        w(root, f"{pkg}/{area}/{mod}.py", "".join(body))
        per_area.setdefault(area, []).append((mod, picks))
    for area, mods in per_area.items():
        w(root, f"{pkg}/{area}/__init__.py", "")
        lines = [f"from {pkg}.{area} import " + ", ".join(m for m, _ in mods) + "\n",
                 "\nROWS = [{'id': 1, 'name': 'a', 'value': 5, 'kind': 'x'}, {'id': 2, 'name': 'b', 'value': 3, 'kind': 'y'},"
                 " {'id': 1, 'name': 'c', 'value': 9, 'kind': 'x'}]\n"]
        for m, picks in mods:
            noun = m.rsplit("_", 1)[0]
            if 0 in picks:
                lines.append(f"\n\ndef test_{m}_total():\n    assert {m}.total_{noun}(ROWS) == 17\n")
            if 6 in picks:
                lines.append(f"\n\ndef test_{m}_dedupe():\n    assert [r['name'] for r in {m}.dedupe_{noun}(ROWS)] == ['a', 'b']\n")
            if 4 in picks:
                lines.append(f"\n\ndef test_{m}_validate():\n    assert {m}.validate_{noun}({{'id': 0, 'value': -1}}) == ['missing id', 'negative value']\n")
        w(root, f"tests/test_{area}.py", "".join(lines))


def build(name: str, dest: Path) -> Path:
    s = SPECS[name]
    dest.mkdir(parents=True, exist_ok=True)
    core_files(s, dest)
    filler(s, dest, N_FILLER[name], seed=sum(map(ord, name)))
    return dest


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in SPECS:
        raise SystemExit(__doc__)
    out = build(sys.argv[1], Path(sys.argv[2]))
    files = [p for p in out.rglob("*") if p.is_file()]
    print(f"{len(files)} files, {sum(len(p.read_text(encoding='utf-8').splitlines()) for p in files)} lines -> {out}")
