"""Environment-driven Flask configuration (12-factor style).

Flask idiom: instead of NestJS's ConfigModule + ConfigService injection,
Flask loads uppercase attributes from a Python class into `app.config`
(a dict-like object accessible via `current_app.config`).
"""

from __future__ import annotations

import os


class BaseConfig:
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-insecure-secret-key")
    SQLALCHEMY_DATABASE_URI: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://tally:tally@localhost:5432/tally",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # flask-smorest / OpenAPI 3 settings (serves Swagger UI at /docs)
    API_TITLE: str = "Tally Ledger API"
    API_VERSION: str = "v1"
    OPENAPI_VERSION: str = "3.0.3"
    OPENAPI_URL_PREFIX: str = "/"
    OPENAPI_SWAGGER_UI_PATH: str = "/docs"
    OPENAPI_SWAGGER_UI_URL: str = "https://cdn.jsdelivr.net/npm/swagger-ui-dist/"

    TESTING: bool = False
    DEBUG: bool = False


class DevelopmentConfig(BaseConfig):
    DEBUG: bool = True


class TestConfig(BaseConfig):
    TESTING: bool = True
    SQLALCHEMY_DATABASE_URI: str = os.getenv(
        "TEST_DATABASE_URL",
        "postgresql+psycopg://tally:tally@localhost:5432/tally_test",
    )
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "WARNING")


class ProductionConfig(BaseConfig):
    DEBUG: bool = False


CONFIG_MAP: dict[str, type[BaseConfig]] = {
    "development": DevelopmentConfig,
    "testing": TestConfig,
    "production": ProductionConfig,
}


def get_config(config_name: str | None = None) -> type[BaseConfig]:
    """Resolve config class by name or FLASK_ENV (defaults to development)."""
    name = (config_name or os.getenv("FLASK_ENV") or "development").lower()
    if name not in CONFIG_MAP:
        valid = ", ".join(sorted(CONFIG_MAP))
        raise ValueError(f"Unknown config '{name}'. Expected one of: {valid}")
    return CONFIG_MAP[name]
