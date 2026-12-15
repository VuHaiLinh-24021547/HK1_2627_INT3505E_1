import os

from flask import Flask, jsonify
from sqlalchemy import create_engine
from sqlalchemy.orm import scoped_session, sessionmaker

from analytics import Base, install_analytics


def create_app(db_url: str | None = None) -> Flask:
    app = Flask(__name__)
    url = db_url or os.getenv("DATABASE_URL", "sqlite:///analytics.db")

    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    engine = create_engine(url, connect_args=connect_args)
    Base.metadata.create_all(engine)
    db = scoped_session(sessionmaker(bind=engine))

    install_analytics(app, db)

    @app.teardown_appcontext
    def _shutdown_session(exception=None):
        db.remove()

    @app.get("/health")
    def health():
        return {"status": "ok"}, 200

    @app.get("/api/v1/pricing")
    def pricing():
        return jsonify({"v": "2026-08-31", "tiers": ["free", "pro", "ent"]}), 200

    @app.post("/api/v1/orders")
    def create_order():
        return jsonify({"id": 1}), 201

    app.extensions["analytics_db"] = db
    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
