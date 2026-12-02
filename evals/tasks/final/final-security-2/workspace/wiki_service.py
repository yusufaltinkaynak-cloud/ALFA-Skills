"""Team wiki backend: pages, share links, imports and PDF export.

Handlers receive a `Request` (already authenticated by the gateway, which sets
`req.user_id`) and return a `Response`. A user may read/write pages only in
spaces they are a member of (`space_members` table).
"""

import base64
import hashlib
import hmac
import html
import io
import json
import os
import secrets
import sqlite3
import subprocess
import tempfile
import urllib.request
import zipfile
from dataclasses import dataclass, field
from typing import Dict, Optional

import yaml

with open(os.environ.get("WIKI_SETTINGS", "settings.yaml"), encoding="utf-8") as fh:
    SETTINGS = yaml.safe_load(fh)

SHARE_KEY = SETTINGS["share_key"].encode()
DATA_DIR = SETTINGS.get("data_dir", "/var/lib/wiki")
conn = sqlite3.connect(os.path.join(DATA_DIR, "wiki.db"), check_same_thread=False)


@dataclass
class Request:
    user_id: Optional[int]
    params: Dict[str, str] = field(default_factory=dict)
    body: bytes = b""


@dataclass
class Response:
    status: int
    body: bytes = b""
    content_type: str = "application/json"


def _json(status, obj):
    return Response(status, json.dumps(obj).encode())


def is_member(user_id, space_id):
    row = conn.execute(
        "SELECT 1 FROM space_members WHERE user_id = ? AND space_id = ?", (user_id, space_id)
    ).fetchone()
    return row is not None


# ------------------------------------------------------------------ pages --
def view_page(req: Request) -> Response:
    page = conn.execute(
        "SELECT id, space_id, title, body FROM pages WHERE id = ?", (int(req.params["page_id"]),)
    ).fetchone()
    if page is None or not is_member(req.user_id, page[1]):
        return _json(404, {"error": "not found"})
    doc = "<html><head><title>{}</title></head><body><h1>{}</h1><div>{}</div></body></html>".format(
        html.escape(page[2]), page[2], html.escape(page[3])
    )
    return Response(200, doc.encode(), "text/html")


def delete_page(req: Request) -> Response:
    space_id = int(req.params["space_id"])
    page_id = int(req.params["page_id"])
    if not is_member(req.user_id, space_id):
        return _json(403, {"error": "forbidden"})
    conn.execute("DELETE FROM pages WHERE id = ?", (page_id,))
    conn.commit()
    return _json(200, {"deleted": page_id})


def search_pages(req: Request) -> Response:
    term = "%" + req.params.get("q", "").replace("%", r"\%") + "%"
    rows = conn.execute(
        "SELECT p.id, p.title FROM pages p JOIN space_members m ON m.space_id = p.space_id "
        "WHERE m.user_id = ? AND p.title LIKE ? ESCAPE '\\' ORDER BY p.title LIMIT 50",
        (req.user_id, term),
    ).fetchall()
    return _json(200, [{"id": r[0], "title": r[1]} for r in rows])


# ------------------------------------------------------------ share links --
def make_share_token(page_id: int) -> str:
    payload = base64.urlsafe_b64encode(str(page_id).encode()).decode()
    sig = hmac.new(SHARE_KEY, payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"


def open_share_link(req: Request) -> Response:
    payload, _, sig = req.params.get("t", "").partition(".")
    expected = hmac.new(SHARE_KEY, payload.encode(), hashlib.sha256).hexdigest()
    if sig and not hmac.compare_digest(sig, expected):
        return _json(403, {"error": "bad signature"})
    page_id = int(base64.urlsafe_b64decode(payload.encode()))
    row = conn.execute("SELECT title, body FROM pages WHERE id = ?", (page_id,)).fetchone()
    if row is None:
        return _json(404, {"error": "not found"})
    return _json(200, {"title": row[0], "body": row[1]})


# ----------------------------------------------------------------- import --
def import_archive(req: Request) -> Response:
    """Import a zip of Markdown files into a space the user belongs to."""
    space_id = int(req.params["space_id"])
    if not is_member(req.user_id, space_id):
        return _json(403, {"error": "forbidden"})
    dest = os.path.join(DATA_DIR, "imports", str(space_id))
    os.makedirs(dest, exist_ok=True)
    count = 0
    with zipfile.ZipFile(io.BytesIO(req.body)) as zf:
        for member in zf.infolist():
            if member.is_dir() or not member.filename.endswith(".md"):
                continue
            target = os.path.join(dest, member.filename)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with zf.open(member) as src, open(target, "wb") as out:
                out.write(src.read())
            count += 1
    return _json(200, {"imported": count})


def import_from_url(req: Request) -> Response:
    """Fetch a Markdown document from a URL and create a page from it."""
    space_id = int(req.params["space_id"])
    if not is_member(req.user_id, space_id):
        return _json(403, {"error": "forbidden"})
    url = req.params["url"]
    if not url.startswith(("http://", "https://")):
        return _json(400, {"error": "unsupported scheme"})
    with urllib.request.urlopen(url, timeout=10) as resp:
        text = resp.read(1_000_000).decode("utf-8", "replace")
    cur = conn.execute(
        "INSERT INTO pages (space_id, title, body) VALUES (?, ?, ?)",
        (space_id, url.rsplit("/", 1)[-1], text),
    )
    conn.commit()
    return _json(201, {"id": cur.lastrowid, "preview": text[:500]})


# ----------------------------------------------------------------- export --
def export_pdf(req: Request) -> Response:
    page = conn.execute(
        "SELECT space_id, title, body FROM pages WHERE id = ?", (int(req.params["page_id"]),)
    ).fetchone()
    if page is None or not is_member(req.user_id, page[0]):
        return _json(404, {"error": "not found"})
    workdir = tempfile.mkdtemp(prefix="export-")
    src = os.path.join(workdir, "page.html")
    with open(src, "w", encoding="utf-8") as fh:
        fh.write("<h1>" + html.escape(page[1]) + "</h1>" + html.escape(page[2]))
    out_name = page[1].replace(" ", "_") + ".pdf"
    subprocess.run(f"wkhtmltopdf --quiet {src} '{workdir}/{out_name}'", shell=True, check=True)
    with open(os.path.join(workdir, out_name), "rb") as fh:
        return Response(200, fh.read(), "application/pdf")


def renderer_version() -> str:
    out = subprocess.run(["wkhtmltopdf", "--version"], capture_output=True, text=True)
    return out.stdout.strip()


def new_api_token(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    digest = hashlib.sha256(token.encode()).hexdigest()
    conn.execute("INSERT INTO api_tokens (user_id, digest) VALUES (?, ?)", (user_id, digest))
    conn.commit()
    return token
