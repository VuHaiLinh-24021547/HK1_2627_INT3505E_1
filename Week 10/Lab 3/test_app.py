from app import app


def test_health():
    client = app.test_client()
    res = client.get("/health")
    assert res.status_code == 200
    assert res.data == b"ok"


def test_create_order_and_metrics():
    client = app.test_client()

    res_order = client.post("/orders")
    assert res_order.status_code == 201
    assert res_order.get_json() == {"id": 42}

    res_metrics = client.get("/metrics")
    assert res_metrics.status_code == 200
    body = res_metrics.get_data(as_text=True)

    assert "flask_http_request_duration_seconds_bucket" in body
    assert "flask_http_request_duration_seconds_sum" in body
    assert "flask_http_request_duration_seconds_count" in body
    assert "flask_http_request_total" in body
