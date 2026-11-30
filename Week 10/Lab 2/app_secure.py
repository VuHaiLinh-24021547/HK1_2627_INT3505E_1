# (1) Secrets từ environment
import os
import sqlite3
from functools import wraps

import jwt
from flask import Flask, request, jsonify, g
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_talisman import Talisman

app = Flask(__name__)
JWT_SECRET = os.environ["JWT_SECRET"]
DB_URL = os.environ["DATABASE_URL"]


def _db_path() -> str:
    if DB_URL.startswith("sqlite:///"):
        return DB_URL[len("sqlite:///"):]
    return DB_URL


def init_db() -> None:
    conn = sqlite3.connect(_db_path())
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                owner TEXT NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


init_db()

# (2) HTTPS / security headers
force_https = os.environ.get("FORCE_HTTPS", "true").lower() == "true"
Talisman(
    app,
    force_https=force_https,
    strict_transport_security=True,
    content_security_policy={"default-src": "'none'"},
)
app.config["DEBUG"] = False


# (3) Rate-limit: user đã verify hoặc IP
def client_key():
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        try:
            claims = jwt.decode(
                auth[7:],
                JWT_SECRET,
                algorithms=["HS256"],
                options={"require": ["sub", "exp"]},
            )
            return "u:" + str(claims["sub"])
        except (jwt.PyJWTError, KeyError):
            pass
    return "ip:" + get_remote_address()


limiter = Limiter(
    client_key,
    app=app,
    storage_uri=os.environ.get("RATELIMIT_STORAGE_URI", "redis://redis:6379"),
)


# (4) Decorator: reject invalid JWT
def jwt_required(f):
    @wraps(f)
    def w(*args, **kwargs):
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return jsonify(err="missing token"), 401
        try:
            g.user = jwt.decode(
                auth[7:],
                JWT_SECRET,
                algorithms=["HS256"],
                options={"require": ["sub", "exp"]},
            )
        except jwt.PyJWTError:
            return jsonify(err="invalid token"), 401
        return f(*args, **kwargs)

    return w


# Endpoint hoàn chỉnh: thứ tự @limiter.limit -> @jwt_required -> handler
@app.post("/items")
@limiter.limit("10/minute")
@jwt_required
def create_item():
    body = request.get_json(silent=True)
    name = body.get("name") if isinstance(body, dict) else None
    if not isinstance(name, str) or not 1 <= len(name) <= 64:
        return {"err": "invalid name"}, 400

    conn = sqlite3.connect(_db_path())
    try:
        cur = conn.execute(
            "INSERT INTO items (name, owner) VALUES (?, ?)",
            (name, str(g.user["sub"])),
        )
        conn.commit()
        item_id = cur.lastrowid
    finally:
        conn.close()

    return {"id": item_id, "name": name}, 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=False)
