# analytics.py — gắn vào Flask app bằng install_analytics(app, db)
import time
from datetime import datetime, timedelta, timezone

from flask import g, request
from sqlalchemy import Column, DateTime, Float, Integer, String, func
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class ApiEvent(Base):
    __tablename__ = "api_events"

    id = Column(Integer, primary_key=True)
    customer_id = Column(String(64), index=True)
    endpoint = Column(String(128), index=True)
    status = Column(Integer, index=True)
    latency_ms = Column(Float)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        index=True,
    )


def install_analytics(app, db):
    @app.before_request
    def _t0():
        g.t0 = time.perf_counter()

    @app.after_request
    def _log(response):
        if request.path.startswith(("/admin", "/api/v1/admin", "/health")):
            return response
        t0 = getattr(g, "t0", None)
        latency_ms = (time.perf_counter() - t0) * 1000 if t0 is not None else 0.0
        db.add(
            ApiEvent(
                customer_id=request.headers.get("X-Customer-Id", "anon"),
                endpoint=request.endpoint or "?",
                status=response.status_code,
                latency_ms=round(latency_ms, 3),
            )
        )
        db.commit()  # production: đẩy Celery / RQ
        return response

    @app.get("/api/v1/admin/metrics")
    def _metrics():
        now = datetime.now(timezone.utc)
        start_of_today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        thirty_days_ago = now - timedelta(days=30)

        today = (
            db.query(func.count(ApiEvent.id))
            .filter(ApiEvent.created_at >= start_of_today)
            .scalar()
            or 0
        )
        mau = (
            db.query(func.count(func.distinct(ApiEvent.customer_id)))
            .filter(ApiEvent.created_at >= thirty_days_ago)
            .scalar()
            or 0
        )
        return {"today_calls": today, "api_mau_30d": mau}
