"""Milestone 1 integration tests: health probes, request IDs, and RFC 7807 errors."""

from __future__ import annotations

from typing import NoReturn

from flask import Flask
from flask.testing import FlaskClient

from app.common.errors import TallyError


def test_healthz_returns_ok_and_generates_request_id(client: FlaskClient) -> None:
    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}
    assert response.headers.get("X-Request-ID")


def test_healthz_echoes_incoming_request_id(client: FlaskClient) -> None:
    response = client.get("/healthz", headers={"X-Request-ID": "req-interview-123"})

    assert response.status_code == 200
    assert response.headers.get("X-Request-ID") == "req-interview-123"


def test_readyz_verifies_postgres_and_redis(client: FlaskClient) -> None:
    response = client.get("/readyz")

    assert response.status_code == 200
    assert response.get_json() == {
        "status": "ok",
        "checks": {"postgres": "ok", "redis": "ok"},
    }


def test_not_found_returns_rfc7807_problem_json(client: FlaskClient) -> None:
    response = client.get("/v1/does-not-exist", headers={"X-Request-ID": "req-404"})

    assert response.status_code == 404
    assert response.mimetype == "application/problem+json"
    body = response.get_json()
    assert body is not None
    assert body["status"] == 404
    assert body["type"] == "https://tally.api/errors/not-found"
    assert body["title"] == "Not Found"
    assert body["request_id"] == "req-404"


def test_domain_error_returns_rfc7807_problem_json(app: Flask, client: FlaskClient) -> None:
    @app.get("/_test/domain-error")
    def _raise_domain_error() -> NoReturn:
        raise TallyError(
            "Debits do not equal credits.",
            status_code=422,
            error_code="unbalanced-entry",
            title="Unbalanced Entry",
        )

    response = client.get("/_test/domain-error", headers={"X-Request-ID": "req-422"})

    assert response.status_code == 422
    assert response.mimetype == "application/problem+json"
    body = response.get_json()
    assert body == {
        "type": "https://tally.api/errors/unbalanced-entry",
        "title": "Unbalanced Entry",
        "status": 422,
        "detail": "Debits do not equal credits.",
        "request_id": "req-422",
    }
