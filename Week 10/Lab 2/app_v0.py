from flask import Flask, request

app = Flask(__name__)


@app.post("/items")
def create_item():
    body = request.get_json(silent=True) or {}
    return {"id": 42, "name": body.get("name", "demo")}, 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
