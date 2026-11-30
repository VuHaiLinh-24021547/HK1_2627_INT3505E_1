import os
from flask import Flask, jsonify
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)

# Nếu chạy Gunicorn multi-worker với PROMETHEUS_MULTIPROC_DIR, dùng GunicornPrometheusMetrics
if os.environ.get("PROMETHEUS_MULTIPROC_DIR"):
    from prometheus_flask_exporter.multiprocess import GunicornPrometheusMetrics

    metrics = GunicornPrometheusMetrics(app)
else:
    metrics = PrometheusMetrics(app)


@app.route("/orders", methods=["POST"])
def create_order():
    return jsonify({"id": 42}), 201


@app.route("/health")
def health():
    return "ok", 200


# http://host:8000/metrics sẵn sàng scrape
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
