"""Derive line numbers for seeded defects in dev tasks from unique code snippets.

Run after editing a dev task's workspace: python evals/tasks/dev/make_ground_truth.py
"""
import json
from pathlib import Path

HERE = Path(__file__).parent

SEEDED = {
    "dev-auditor-1": ("orders.py", [
        ("free-shipping-boundary", "if subtotal(order) > FREE_SHIPPING_THRESHOLD:", 0, "threshold is inclusive per docstring; > should be >="),
        ("mutable-default-tags", "def add_item(order: Order, sku: str, price: float, qty: int = 1, tags=[])", 0, "shared mutable default list across calls"),
        ("paginate-off-by-one", "start = page * per_page", 0, "pages are 1-based; should be (page - 1) * per_page"),
        ("naive-now", "now = now or dt.datetime.now()", 1, "naive datetime compared with aware UTC timestamps -> TypeError"),
        ("file-not-closed", 'f = open(path, encoding="utf-8")', 0, "file handle never closed (no with)"),
        ("top-customers-order", "ranked = sorted(spend.items(), key=lambda kv: kv[1])", 1, "ascending sort returns lowest spenders"),
    ]),
    "dev-security-1": ("app.py", [
        ("hardcoded-secret", 'app.secret_key = "dev-secret-change-me-2024"', 0, "hard-coded Flask secret key allows session forgery (CWE-798)"),
        ("md5-passwords", "return hashlib.md5(pw.encode()).hexdigest()", 0, "unsalted MD5 password hashing (CWE-916)"),
        ("idor-get-note", 'row = db().execute("SELECT owner, body FROM notes WHERE id = ?", (note_id,)).fetchone()', 3, "any user can read any note: owner not checked (CWE-639)"),
        ("sqli-search", "sql = f\"SELECT id, body FROM notes WHERE owner = {uid} AND body LIKE '%{q}%'\"", 1, "SQL injection via q (CWE-89)"),
        ("path-traversal-export", "return send_file(os.path.join(EXPORT_DIR, name))", 0, "path traversal via <path:name> (CWE-22)"),
        ("cmd-injection-backup", 'subprocess.run(f"tar czf {target} {DB}", shell=True, check=True)', 0, "command injection via target, shell=True (CWE-78)"),
        ("missing-admin-check", "@app.post(\"/admin/backup\")", 3, "admin endpoint only checks login, not ADMINS (CWE-862)"),
    ]),
}


def main():
    for task, (fname, bugs) in SEEDED.items():
        lines = (HERE / task / "workspace" / fname).read_text(encoding="utf-8").splitlines()
        out = []
        for bug_id, snippet, extra, desc in bugs:
            hits = [i + 1 for i, l in enumerate(lines) if snippet in l]
            assert len(hits) == 1, (task, bug_id, hits)
            out.append({"id": bug_id, "file": fname, "lines": [hits[0], hits[0] + extra], "desc": desc})
            print(task, bug_id, hits[0], "+", extra)
        gt = {"line_tolerance": 2, "bugs": out}
        (HERE / task / "hidden").mkdir(exist_ok=True)
        (HERE / task / "hidden" / "ground_truth.json").write_text(json.dumps(gt, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
