"""Flask application factory.

Flask idiom: `create_app()` builds and configures a fresh Flask instance on
demand instead of using a module-level global `app`. This makes testing with
`TestConfig` clean and prevents import-time side effects.
"""

from __future__ import annotations

from flask import Flask

from app.api.health import health_bp
from app.common.errors import register_error_handlers
from app.common.logging import configure_logging
from app.common.request_id import register_request_id_hooks
from app.config import get_config
from app.extensions import api, db, migrate


def create_app(config_name: str | None = None) -> Flask:
    """Create and configure the Tally Flask application."""
    app = Flask(__name__)
    config_cls = get_config(config_name)
    app.config.from_object(config_cls)

    configure_logging(app.config["LOG_LEVEL"])

    # Two-phase extension initialization
    db.init_app(app)
    migrate.init_app(app, db)
    api.init_app(app)

    # Cross-cutting hooks and global error handling
    register_request_id_hooks(app)
    register_error_handlers(app)

    # Register blueprints
    app.register_blueprint(health_bp)

    return app
