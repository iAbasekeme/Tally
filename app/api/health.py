"""Liveness (/healthz) and readiness (/readyz) endpoints.

Flask idiom: a Blueprint groups related routes (like a NestJS Module + Controller).
"""

from __future__ import annotations

import structlog
from flask import Blueprint, Response, jsonify
from sqlalchemy import text

from app.extensions import db, get_redis_client

health_bp = Blueprint("health", __name__)
logger = structlog.get_logger(__name__)


@health_bp.get("/healthz")
def healthz() -> tuple[Response, int]:
    """Liveness probe: confirms the process is up and serving HTTP."""
    return jsonify({"status": "ok"}), 200


@health_bp.get("/readyz")
def readyz() -> tuple[Response, int]:
    """Readiness probe: verifies PostgreSQL and Redis are reachable."""
    checks: dict[str, str] = {}
    healthy = True

    try:
        db.session.execute(text("SELECT 1"))
        checks["postgres"] = "ok"
    except Exception as exc:
        healthy = False
        checks["postgres"] = "error"
        logger.error("readyz.postgres_failed", error=str(exc))

    try:
        redis_client = get_redis_client()
        redis_client.ping()
        checks["redis"] = "ok"
    except Exception as exc:
        healthy = False
        checks["redis"] = "error"
        logger.error("readyz.redis_failed", error=str(exc))

    status_code = 200 if healthy else 503
    return jsonify({"status": "ok" if healthy else "degraded", "checks": checks}), status_code
