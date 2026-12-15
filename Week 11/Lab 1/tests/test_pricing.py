def test_pricing_200(client):
    res = client.get("/api/v1/pricing")
    assert res.status_code == 200
    assert res.headers["Cache-Control"] == "public, max-age=60"


def test_version_match(client):
    assert client.get("/api/v1/pricing").headers["X-Pricing-Version"] == "2026-08-31"


def test_free_zero(client):
    res = client.get("/api/v1/usage/c1?tier=free")
    assert res.status_code == 200
    assert res.json["cost_usd"] == 0.0
    assert res.headers["Cache-Control"] == "no-store"
