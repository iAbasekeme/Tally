"""Shared pytest fixtures for Tally.

Pytest idiom: fixtures declared in `conftest.py` are automatically discovered
by any test in this directory or subdirectories — no import needed.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from flask import Flask
from flask.testing import FlaskClient

from app import create_app


@pytest.fixture()
def app() -> Iterator[Flask]:
    """Create a fresh Flask app configured for testing."""
    application = create_app("testing")
    with application.app_context():
        yield application


@pytest.fixture()
def client(app: Flask) -> FlaskClient:
    """Flask test client (analogous to NestJS supertest against app.getHttpServer())."""
    return app.test_client()
