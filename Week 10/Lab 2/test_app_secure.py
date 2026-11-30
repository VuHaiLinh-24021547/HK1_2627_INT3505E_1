import importlib
import os
import time
import jwt
import pytest


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_items.db"
    monkeypatch.setenv("JWT_SECRET", "test-super-secret-key-32-bytes!!")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("RATELIMIT_STORAGE_URI", "memory://")
    monkeypatch.setenv("FORCE_HTTPS", "true")

    import app_secure
    importlib.reload(app_secure)
    return app_secure.app.test_client()


def _make_token(sub="user1", ttl=300, secret="test-super-secret-key-32-bytes!!"):
    return jwt.encode({"sub": sub, "exp": int(time.time()) + ttl}, secret, algorithm="HS256")


def test_missing_token_returns_401(client):
    res = client.post("/items", json={"name": "book"}, base_url="https://localhost")
    assert res.status_code == 401
    assert res.get_json() == {"err": "missing token"}


def test_invalid_token_returns_401(client):
    res = client.post(
        "/items",
        json={"name": "book"},
        headers={"Authorization": "Bearer not-a-valid-jwt"},
        base_url="https://localhost",
    )
    assert res.status_code == 401
    assert res.get_json() == {"err": "invalid token"}


def test_expired_token_returns_401(client):
    expired = _make_token(ttl=-10)
    res = client.post(
        "/items",
        json={"name": "book"},
        headers={"Authorization": f"Bearer {expired}"},
        base_url="https://localhost",
    )
    assert res.status_code == 401
    assert res.get_json() == {"err": "invalid token"}


def test_invalid_name_returns_400(client):
    token = _make_token(sub="validator-user")
    res = client.post(
        "/items",
        json={"name": ""},
        headers={"Authorization": f"Bearer {token}"},
        base_url="https://localhost",
    )
    assert res.status_code == 400
    assert res.get_json() == {"err": "invalid name"}


def test_valid_request_returns_201_and_security_headers(client):
    token = _make_token(sub="alice")
    res = client.post(
        "/items",
        json={"name": "book"},
        headers={"Authorization": f"Bearer {token}"},
        base_url="https://localhost",
    )
    assert res.status_code == 201
    data = res.get_json()
    assert isinstance(data["id"], int)
    assert data["name"] == "book"
    assert res.headers.get("Content-Security-Policy") == "default-src 'none'"
    assert "Strict-Transport-Security" in res.headers


def test_rate_limit_exceeded_returns_429(client):
    token = _make_token(sub="rate-limit-user")
    headers = {"Authorization": f"Bearer {token}"}

    for _ in range(10):
        res = client.post("/items", json={"name": "book"}, headers=headers, base_url="https://localhost")
        assert res.status_code == 201

    res_11 = client.post("/items", json={"name": "book"}, headers=headers, base_url="https://localhost")
    assert res_11.status_code == 429


def test_http_redirects_to_https(client):
    res = client.post("/items", json={"name": "book"}, base_url="http://localhost")
    assert res.status_code == 302
    assert res.headers["Location"].startswith("https://")
