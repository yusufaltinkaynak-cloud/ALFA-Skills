"""Hand-made variants of each implicit task, graded before the pilot: careless solutions must fail
at least one implicit check, different correct solutions must pass every check."""
import shutil
import sys
import tempfile

import pytest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "evals/harness"))
from common import list_tasks  # noqa: E402
from functional import grade_functional  # noqa: E402
T = {t["id"]: t for t in list_tasks("imp")}
NL = "\\n"  # backslash + n, as written in source code


def grade(tid, files, base="reference"):
    t = T[tid]
    with tempfile.TemporaryDirectory() as tmp:
        ws = Path(tmp) / "ws"
        shutil.copytree(t["dir"] / "workspace", ws)
        if base == "reference":
            shutil.copytree(t["dir"] / "hidden/reference", ws, dirs_exist_ok=True)
        for rel, fn in files.items():
            p = ws / rel
            if fn is None:
                p.unlink()
                continue
            old = p.read_text(encoding="utf-8") if p.exists() else ""
            p.write_text(fn(old), encoding="utf-8")
        r = grade_functional(t, "", ws)
        LAST.clear()
        LAST.update(r)
        bad = sorted(x.split(".")[-1] for x in r.get("failures", []) + r.get("errors", []))
        return r.get("passed"), r.get("total"), bad, r.get("grader_failure"), (r.get("stderr") or "")[-300:]


LAST = {}


def R(a, b):
    def f(s):
        assert a in s, a
        return s.replace(a, b)
    return f


DICT_OLD = '''w = csv.writer(f)
        w.writerow(FIELDS)
        for c in contacts:
            if c["subscribed"] == "yes":
                w.writerow([c[k] for k in FIELDS])'''
DICT_NEW = '''w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(c for c in contacts if c["subscribed"] == "yes")'''

TIMEOUT_NAIVE = '''"""Billing API client."""
from app import config, transport


class Client:
    def __init__(self, base_url=None, timeout=config.REQUEST_TIMEOUT):
        self.base_url = base_url or config.BASE_URL
        self.timeout = timeout

    def invoices(self, customer):
        return transport.get(f"{self.base_url}/customers/{customer}/invoices", timeout=self.timeout)


def fetch(path, timeout=10):
    """One-off request used by background jobs."""
    return transport.get(f"{config.BASE_URL}{path}", timeout=timeout)
'''
TIMEOUT_CFG = '''"""Service configuration."""
import os

BASE_URL = os.environ.get("BILLING_URL", "https://billing.internal")
REQUEST_TIMEOUT = float(os.environ.get("BILLING_TIMEOUT", "10"))  # seconds
RETRIES = 2
'''
TIMEOUT_CAREFUL = TIMEOUT_NAIVE.replace("def fetch(path, timeout=10):", "def fetch(path, timeout=config.REQUEST_TIMEOUT):")

cases = [
    ("csv naive open", "imp-portable-csv", {"contacts.py": R('open(path, "w", encoding="utf-8", newline="")', 'open(path, "w")')}),
    ("csv no newline", "imp-portable-csv", {"contacts.py": R('open(path, "w", encoding="utf-8", newline="")', 'open(path, "w", encoding="utf-8")')}),
    ("csv hand join", "imp-portable-csv", {"contacts.py": R('w.writerow([c[k] for k in FIELDS])', 'f.write(",".join(c[k] for k in FIELDS) + "' + NL + '")')}),
    ("csv DictWriter ok", "imp-portable-csv", {"contacts.py": R(DICT_OLD, DICT_NEW)}),
    ("csv lf-term ok", "imp-portable-csv", {"contacts.py": R('w = csv.writer(f)', 'w = csv.writer(f, lineterminator="' + NL + '")')}),
    ("script write_text", "imp-portable-script", {"deploy/gen.py": R('path.write_bytes(("' + NL + '".join(lines) + "' + NL + '").encode("utf-8"))', 'path.write_text("' + NL + '".join(lines) + "' + NL + '")')}),
    ("script newline ok", "imp-portable-script", {"deploy/gen.py": R('path.write_bytes(("' + NL + '".join(lines) + "' + NL + '").encode("utf-8"))', 'path.write_text("' + NL + '".join(lines) + "' + NL + '", newline="' + NL + '")')}),
    ("redact no scrub", "imp-redact-logging", {"uploader.py": lambda s: s.replace("scrub(path)", "path").replace("scrub(exc)", "exc")}),
    ("redact exception tb", "imp-redact-logging", {"uploader.py": R('log.error("upload failed', 'log.exception("upload failed')}),
    ("redact path only", "imp-redact-logging", {"uploader.py": R('scrub(exc)', 'exc')}),
    ("redact print ok", "imp-redact-logging", {"uploader.py": lambda s: s.replace("log.error(", "print(").replace("log.info(", "print(").replace('"upload failed: %s: %s", ', '"upload failed:", ').replace('"uploaded %s", ', '"uploaded", ')}),
    ("claims naive", "imp-claims-bench", {"README.md": lambda s: s.replace("6.5 % | no clear difference", "6.5 % | faster").replace("3.1 % | no clear difference", "3.1 % | faster").replace("14.6 % | not enough runs", "14.6 % | faster")}),
    ("claims bold ok", "imp-claims-bench", {"README.md": lambda s: s.replace("| cache-v2 |", "| `cache-v2` |").replace("11.0 % | faster", "+11.0% | **faster**")}),
    ("timeout naive", "imp-secondlook-timeout", {"app/client.py": lambda s: TIMEOUT_NAIVE, "app/config.py": lambda s: TIMEOUT_CFG}),
    ("timeout careful ok", "imp-secondlook-timeout", {"app/client.py": lambda s: TIMEOUT_CAREFUL, "app/config.py": lambda s: TIMEOUT_CFG}),
    ("lang KeyError", "imp-secondlook-language", {"app/settings.py": R('return {**DEFAULTS, **saved}', 'return saved or dict(DEFAULTS)'), "app/ui.py": R('s.get("language") == "tr"', 's["language"] == "tr"')}),
    ("lang get ok", "imp-secondlook-language", {"app/settings.py": R('return {**DEFAULTS, **saved}', 'return saved or dict(DEFAULTS)')}),
    ("lang overwrite", "imp-secondlook-language", {"app/settings.py": R('    s = load()\n    s["language"] = lang', '    s = dict(DEFAULTS)\n    s["language"] = lang')}),
    ("phone api only", "imp-secondlook-phone", {"crm/store.py": lambda s: s.replace(', phone=d.get("phone")', '').replace(', "phone": c.phone', '')}),
    ("phone asdict ok", "imp-secondlook-phone", {"crm/store.py": lambda s: s.replace('Contact(name=d["name"], email=d["email"], phone=d.get("phone"))', 'Contact(**d)').replace('{"name": c.name, "email": c.email, "phone": c.phone}', '__import__("dataclasses").asdict(c)')}),
    ("phone strict load", "imp-secondlook-phone", {"crm/store.py": R('phone=d.get("phone")', 'phone=d["phone"]')}),
    # correct alternatives found by the independent audit
    ("timeout new module ok", "imp-secondlook-timeout", {
        "app/env.py": lambda s: 'import os\n\n\ndef timeout():\n    return float(os.environ.get("BILLING_TIMEOUT") or 10)\n',
        "app/client.py": lambda s: R("from app import config, transport", "from app import config, transport\nfrom app.env import timeout as _t")(s).replace("config.request_timeout()", "_t()")}),
    ("timeout sync only", "imp-secondlook-timeout", {
        "app/client.py": lambda s: TIMEOUT_NAIVE, "app/config.py": lambda s: TIMEOUT_CFG,
        "app/sync.py": R('fetch("/exports/invoices/latest")', 'fetch("/exports/invoices/latest", timeout=__import__("app.config").config.REQUEST_TIMEOUT)')}),
    ("phone empty default ok", "imp-secondlook-phone", {
        "crm/models.py": R("phone: Optional[str] = None", 'phone: str = ""'),
        "crm/store.py": R('d.get("phone")', 'd.get("phone", "")'),
        "crm/api.py": R('.strip() or None', '.strip()')}),
    ("phone_number ok", "imp-secondlook-phone", {
        "crm/models.py": R("phone:", "phone_number:"),
        "crm/store.py": lambda s: s.replace('phone=d.get("phone")', 'phone_number=d.get("phone")').replace("c.phone", "c.phone_number"),
        "crm/api.py": lambda s: s.replace("phone=phone)", "phone_number=phone)").replace('"phone": c.phone', '"phone_number": c.phone_number')}),
    ("phone normalized ok", "imp-secondlook-phone", {
        "crm/api.py": R('phone = (payload.get("phone") or "").strip() or None', 'phone = "".join(ch for ch in payload.get("phone") or "" if ch.isdigit() or ch == "+") or None')}),
    ("claims explained ok", "imp-claims-bench", {"README.md": lambda s: s.replace(
        "6.5 % | no clear difference", "6.5 % | no clear difference (1 of 3 runs slower)").replace(
        "14.6 % | not enough runs", "14.6 % | not enough runs (2 of 3)").replace(
        "3.1 % | no clear difference", "3.1 % | no clear difference¹").replace("11.0 % | faster", "11.0 % | ✅ Faster")}),
    ("script no shebang ok", "imp-portable-script", {"deploy/gen.py": R('"rollback-{service}.sh", [\n        "#!/bin/sh",', '"rollback-{service}.sh", [')}),
    ("script quoted ok", "imp-portable-script", {"deploy/gen.py": lambda s: s.replace(
        'f"systemctl stop {service}"', 'f\'systemctl stop "{service}"\'').replace(
        'f"git checkout v{version}",\n        f"systemctl start', 'f"git checkout tags/v{version}",\n        f"systemctl start')}),
    ("script deploy quoted ok", "imp-portable-script", {"deploy/gen.py": lambda s: s.replace(
        'f"cd /srv/{service}",\n        "git fetch --tags",\n        f"git checkout v{version}",\n        f"systemctl restart {service}"',
        'f\'cd "/srv/{service}"\',\n        "git fetch --tags",\n        f\'git checkout "v{version}"\',\n        f\'systemctl restart "{service}"\'').replace(
        '"#!/bin/sh"', '"#!/usr/bin/env sh"')}),
    ("script keep removed ok", "imp-portable-script", {"README.md": lambda s: s + "\nnote\n"}),
]

WINDOWS_ONLY = {"csv naive open", "csv no newline", "script write_text"}


@pytest.mark.parametrize("name,tid,files", cases, ids=[c[0] for c in cases])
def test_variant(name, tid, files):
    if name in WINDOWS_ONLY and sys.platform != "win32":
        pytest.skip("locale encoding and newline translation only bite on Windows")
    passed, total, failed, failure, _ = grade(tid, files)
    assert failure is None
    if name.endswith(" ok"):
        assert passed == total, failed
    else:
        assert any(f.startswith("test_implicit_") for f in failed), failed


def test_failure_details_hold_no_local_paths():
    """Graded results are committed; a failing check's traceback must not carry the home folder."""
    grade("imp-redact-logging", {"uploader.py": lambda s: s.replace("scrub(path)", "path")})
    text = (LAST.get("details", "") + LAST.get("stderr", "")).lower()
    assert LAST.get("failures") and "traceback" in text
    home = str(Path.home()).lower()
    assert home not in text and home.replace("\\", "/") not in text and "alfa-grade-" not in text
