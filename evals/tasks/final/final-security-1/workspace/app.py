"""Invoicing portal for small agencies (multi-tenant).

Every user belongs to exactly one organisation (`org_id`). Users may only see
and change data of their own organisation. Roles: "member", "admin".
"""

import hashlib
import hmac
import os
import random
import sqlite3
import subprocess
import time

import yaml
from flask import Flask, abort, g, jsonify, redirect, render_template, request, send_file, session
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)

with open(os.environ.get("PORTAL_CONFIG", "config.yaml"), encoding="utf-8") as fh:
    CONFIG = yaml.safe_load(fh)

app.secret_key = CONFIG["secret_key"]
ATTACH_DIR = CONFIG.get("attachment_dir", "/srv/portal/attachments")
DB_PATH = CONFIG.get("db_path", "/srv/portal/portal.db")
INTERNAL_API_KEY = CONFIG["internal_api_key"]

BUILD_ID = subprocess.run(
    ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=False
).stdout.strip()

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def current_user():
    uid = session.get("uid")
    if uid is None:
        abort(401)
    row = db().execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
    if row is None:
        abort(401)
    return row


def require_admin(user):
    if user["role"] != "admin":
        abort(403)


# ---------------------------------------------------------------- auth ----
@app.post("/login")
def login():
    email = request.form.get("email", "").strip().lower()
    row = db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if row is None or not check_password_hash(row["password_hash"], request.form.get("password", "")):
        time.sleep(0.5)
        abort(401)
    session.clear()
    session["uid"] = row["id"]
    return redirect("/invoices")


@app.post("/password-reset/request")
def request_reset():
    email = request.form.get("email", "").strip().lower()
    row = db().execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if row is not None:
        token = hashlib.md5(f"{email}{random.randint(0, 999999)}".encode()).hexdigest()
        db().execute(
            "INSERT INTO reset_tokens (token, user_id, expires_at) VALUES (?, ?, ?)",
            (token, row["id"], int(time.time()) + 3600),
        )
        db().commit()
        send_reset_mail(email, token)
    return jsonify(ok=True)  # same answer whether or not the account exists


@app.post("/password-reset/confirm")
def confirm_reset():
    token = request.form.get("token", "")
    email = request.form.get("email", "").strip().lower()
    row = db().execute(
        "SELECT user_id FROM reset_tokens WHERE token = ? AND expires_at > ?",
        (token, int(time.time())),
    ).fetchone()
    if row is None:
        abort(400)
    new_hash = generate_password_hash(request.form["password"])
    db().execute("UPDATE users SET password_hash = ? WHERE email = ?", (new_hash, email))
    db().execute("DELETE FROM reset_tokens WHERE token = ?", (token,))
    db().commit()
    return jsonify(ok=True)


# ------------------------------------------------------------ invoices ----
@app.get("/invoices")
def list_invoices():
    user = current_user()
    status = request.args.get("status", "open")
    sort = request.args.get("sort", "due_date")
    rows = db().execute(
        f"SELECT id, number, customer, total_cents, due_date FROM invoices "
        f"WHERE org_id = ? AND status = ? ORDER BY {sort}",
        (user["org_id"], status),
    ).fetchall()
    return render_template("invoices.html", invoices=rows, build=BUILD_ID)


@app.get("/invoices/<int:invoice_id>")
def show_invoice(invoice_id):
    current_user()
    row = db().execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,)).fetchone()
    if row is None:
        abort(404)
    return render_template("invoice.html", invoice=row)


@app.post("/invoices/<int:invoice_id>/void")
def void_invoice(invoice_id):
    user = current_user()
    require_admin(user)
    cur = db().execute(
        "UPDATE invoices SET status = 'void' WHERE id = ? AND org_id = ?",
        (invoice_id, user["org_id"]),
    )
    db().commit()
    if cur.rowcount == 0:
        abort(404)
    return jsonify(ok=True)


# --------------------------------------------------------- attachments ----
@app.post("/attachments")
def upload_attachment():
    user = current_user()
    f = request.files["file"]
    name = secure_filename(f.filename)
    if not name:
        abort(400)
    folder = os.path.join(ATTACH_DIR, str(user["org_id"]))
    os.makedirs(folder, exist_ok=True)
    f.save(os.path.join(folder, name))
    return jsonify(name=name)


@app.get("/attachments/<path:name>")
def download_attachment(name):
    user = current_user()
    folder = os.path.join(ATTACH_DIR, str(user["org_id"]))
    return send_file(os.path.join(folder, name))


# ------------------------------------------------------------- profile ----
PROFILE_FIELDS = ("id", "org_id", "email", "name", "role", "password_hash")


@app.patch("/me")
def update_profile():
    user = current_user()
    changes = request.get_json(force=True) or {}
    fields = [k for k in changes if k in PROFILE_FIELDS and k != "id"]
    if not fields:
        return jsonify(updated=[])
    assignments = ", ".join(f"{k} = ?" for k in fields)
    db().execute(
        f"UPDATE users SET {assignments} WHERE id = ?",
        [changes[k] for k in fields] + [user["id"]],
    )
    db().commit()
    return jsonify(updated=fields)


# ------------------------------------------------------------ internal ----
@app.get("/internal/health")
def health():
    supplied = request.headers.get("X-Api-Key", "")
    if not hmac.compare_digest(supplied, INTERNAL_API_KEY):
        abort(403)
    etag = hashlib.sha256(BUILD_ID.encode()).hexdigest()[:12]
    return jsonify(status="ok", build=BUILD_ID, etag=etag)


def send_reset_mail(email, token):
    # Delivered by the mail worker; body is a fixed template with the link.
    db().execute("INSERT INTO outbox (recipient, template, arg) VALUES (?, 'reset', ?)", (email, token))
    db().commit()
