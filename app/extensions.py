"""Flask extension instances.

Flask idiom (two-phase initialization): extensions are instantiated here
*without* an `app` argument so modules can import `db` without circular
imports. Inside `create_app()`, we call `db.init_app(app)` to bind them.
"""

from __future__ import annotations

from flask import current_app
from flask_migrate import Migrate
from flask_smorest import Api
from flask_sqlalchemy import SQLAlchemy
from redis import Redis
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """SQLAlchemy 2.0 declarative base for typed Mapped[] models."""


db = SQLAlchemy(model_class=Base)
migrate = Migrate()
api = Api()


def get_redis_client() -> Redis:
    """Return a Redis client configured from the active Flask app."""
    redis_url: str = current_app.config["REDIS_URL"]
    return Redis.from_url(redis_url, decode_responses=True, socket_connect_timeout=2)
