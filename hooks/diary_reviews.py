"""Loopback-only visitor reviews shared by MkDocs serve and the desktop preview."""
from contextlib import closing
from datetime import datetime, timezone
import hashlib
from http.cookies import SimpleCookie, CookieError
import json
from pathlib import Path
import re
import secrets
import sqlite3
from urllib.parse import parse_qs, urlsplit

ENDPOINT = "_tea/reviews"
MAX_BODY = 8192
COOKIE = "tea_diary_visitor"
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}


def visitor(cookie):
    jar = SimpleCookie()
    try:
        jar.load(cookie)
    except CookieError:
        pass
    token = jar[COOKIE].value if COOKIE in jar else ""
    if not re.fullmatch(r"[a-f0-9]{64}", token):
        token = secrets.token_hex(32)
    return token, hashlib.sha256(token.encode()).hexdigest()


def update(db, work, owner, data):
    if not isinstance(data, dict):
        raise ValueError
    if data.get("action") == "remove":
        db.execute("DELETE FROM reviews WHERE work=? AND owner=?", (work, owner))
        return
    name, text, score, spoiler = (data.get(key) for key in ("name", "text", "score", "spoiler"))
    if not isinstance(name, str) or not isinstance(text, str) or not isinstance(spoiler, bool):
        raise ValueError
    name, text = name.strip(), text.strip()
    if (len(name) > 24 or len(text) > 500 or "\n" in name or "\r" in name or "\0" in name + text
            or (score is not None and (type(score) is not int or not 1 <= score <= 10))
            or (score is None and not text)):
        raise ValueError
    db.execute("""INSERT INTO reviews (work, owner, name, score, text, spoiler, updated)
                  VALUES (?, ?, ?, ?, ?, ?, ?)
                  ON CONFLICT(work, owner) DO UPDATE SET
                  name=excluded.name, score=excluded.score, text=excluded.text,
                  spoiler=excluded.spoiler, updated=excluded.updated""",
               (work, owner, name or "茶会的朋友", score, text, int(spoiler and bool(text)),
                datetime.now(timezone.utc).isoformat()))


def reviews(root, work, owner, data=None):
    source = json.loads((root / "docs/assets/anime/watchlist.json").read_text(encoding="utf-8-sig"))
    groups = [g["anime"] for g in source["watching"]] + [source["planned"], source["recommended"]]
    if not any(item["id"] == work for items in groups for item in items):
        raise LookupError
    output = root / "output"
    output.mkdir(exist_ok=True)
    with closing(sqlite3.connect(output / "diary-preview.sqlite3")) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("""CREATE TABLE IF NOT EXISTS reviews (
            work TEXT NOT NULL, owner TEXT NOT NULL, name TEXT NOT NULL, score INTEGER,
            text TEXT NOT NULL, spoiler INTEGER NOT NULL, updated TEXT NOT NULL,
            PRIMARY KEY (work, owner))""")
        if data is not None:
            update(db, work, owner, data)
        rows = db.execute("""SELECT name, score, text, spoiler, updated, owner=? AS mine
                             FROM reviews WHERE work=? ORDER BY updated DESC""", (owner, work))
        return {"reviews": [dict(row) for row in rows]}


def handle(root, method, query, headers, stream, peer):
    """Both servers pass the same request metadata. Never trust client identity fields."""
    host = headers.get("Host", "")
    if (peer not in LOCAL_HOSTS or
            not re.fullmatch(r"(?:localhost|127\.0\.0\.1|\[::1\])(?::[0-9]+)?", host)):
        return 403, {}, None
    if method not in ("GET", "POST"):
        return 405, {}, None
    try:
        token, owner = visitor(headers.get("Cookie", ""))
        work = parse_qs(query, max_num_fields=2).get("id", [""])[0]
        data = None
        if method == "POST":
            if headers.get("Origin") != "http://" + host:
                return 403, {}, None
            if headers.get("Content-Type", "").split(";")[0].lower() != "application/json":
                return 415, {}, None
            size = int(headers.get("Content-Length") or 0)
            if not 0 < size <= MAX_BODY:
                return 413, {}, None
            data = json.loads(stream.read(size).decode("utf-8"))
            if not isinstance(data, dict):
                raise ValueError
        result = reviews(Path(root), work, owner, data)
        return 200, result, f"{COOKIE}={token}; Path=/; Max-Age=31536000; HttpOnly; SameSite=Strict"
    except LookupError:
        return 404, {}, None
    except (ValueError, UnicodeError):
        return 400, {}, None
    except (OSError, sqlite3.Error):
        return 503, {}, None


def serve_handler(handler, root):
    """Return False for regular files on the desktop manager's HTTP server."""
    url = urlsplit(handler.path)
    if url.path != "/" + ENDPOINT:
        return False
    code, result, cookie = handle(root, handler.command, url.query, handler.headers,
                                  handler.rfile, handler.client_address[0])
    body = json.dumps(result).encode()
    handler.send_response(code)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    if cookie:
        handler.send_header("Set-Cookie", cookie)
    handler.end_headers()
    handler.wfile.write(body)
    return True


def on_serve(server, *, config, builder):
    """MkDocs installs this only for local serve. Nothing is copied into site/."""
    if urlsplit(server.url).hostname not in LOCAL_HOSTS:
        return server
    root = Path(config.docs_dir).parent
    files = server.get_app()
    route = server.mount_path.rstrip("/") + "/" + ENDPOINT

    def app(env, respond):
        if env["PATH_INFO"] != route:
            return files(env, respond)
        headers = {k: env.get("HTTP_" + k.upper(), "") for k in ("Host", "Origin", "Cookie")}
        headers.update({"Content-Type": env.get("CONTENT_TYPE", ""),
                        "Content-Length": env.get("CONTENT_LENGTH", "")})
        code, result, cookie = handle(root, env["REQUEST_METHOD"], env.get("QUERY_STRING", ""),
                                     headers, env["wsgi.input"], env["REMOTE_ADDR"])
        body = json.dumps(result).encode()
        response = [("Content-Type", "application/json"), ("Content-Length", str(len(body))),
                    ("Cache-Control", "no-store")]
        if cookie:
            response.append(("Set-Cookie", cookie))
        respond(f"{code} " + ("OK" if code == 200 else "Error"), response)
        return [body]

    server.set_app(app)
    return server
