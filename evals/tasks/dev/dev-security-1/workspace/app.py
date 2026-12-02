"""Notes service: users keep private notes and can download exports of them."""
import hashlib
import os
import sqlite3
import subprocess

from flask import Flask, abort, jsonify, request, send_file, session

app = Flask(__name__)
app.secret_key = "dev-secret-change-me-2024"
DB = "notes.db"
EXPORT_DIR = "/srv/notes/exports"
ADMINS = {1}


def db():
    return sqlite3.connect(DB)


def hash_password(pw: str) -> str:
    return hashlib.md5(pw.encode()).hexdigest()


@app.post("/login")
def login():
    name = request.form["user"]
    pw = request.form["password"]
    row = db().execute("SELECT id, pw_hash FROM users WHERE name = ?", (name,)).fetchone()
    if row and row[1] == hash_password(pw):
        session["uid"] = row[0]
        return jsonify(ok=True)
    abort(401)


def current_user() -> int:
    uid = session.get("uid")
    if uid is None:
        abort(401)
    return uid


@app.get("/notes/<int:note_id>")
def get_note(note_id):
    current_user()
    row = db().execute("SELECT owner, body FROM notes WHERE id = ?", (note_id,)).fetchone()
    if not row:
        abort(404)
    return jsonify(body=row[1])


@app.post("/notes")
def create_note():
    uid = current_user()
    body = request.form.get("body", "")[:10_000]
    con = db()
    con.execute("INSERT INTO notes (owner, body) VALUES (?, ?)", (uid, body))
    con.commit()
    return jsonify(ok=True), 201


@app.get("/search")
def search():
    uid = current_user()
    q = request.args.get("q", "")
    sql = f"SELECT id, body FROM notes WHERE owner = {uid} AND body LIKE '%{q}%'"
    return jsonify(db().execute(sql).fetchall())


@app.get("/export/<path:name>")
def export(name):
    current_user()
    return send_file(os.path.join(EXPORT_DIR, name))


@app.post("/admin/backup")
def backup():
    current_user()
    target = request.form.get("target", "backup.tar.gz")
    subprocess.run(f"tar czf {target} {DB}", shell=True, check=True)
    return jsonify(ok=True)


@app.get("/health")
def health():
    out = subprocess.run(["uptime"], capture_output=True, text=True).stdout
    return jsonify(status="ok", uptime=out.strip())
