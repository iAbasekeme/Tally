"""Per-request correlation ID middleware.

Flask idiom: `before_request` and `after_request` hooks are the Flask
equivalent of NestJS interceptors/middleware. `flask.g` is a request-scoped
namespace (similar to AsyncLocalStorage / req object in Node/NestJS).
"""

from __future__ import annotations

import uuid

import structlog
from flask import Flask, Response, g, request

REQUEST_ID_HEADER = "X-Request-ID"


def get_request_id() -> str:
    """Return the current request's correlation ID, if inside a request context."""
    req_id: str | None = getattr(g, "request_id", None)
    return req_id or ""


def register_request_id_hooks(app: Flask) -> None:
    """Bind X-Request-ID to flask.g, structlog contextvars, and response headers."""

    @app.before_request
    def _bind_request_id() -> None:
        incoming = request.headers.get(REQUEST_ID_HEADER, "").strip()
        req_id = incoming if incoming else str(uuid.uuid4())
        g.request_id = req_id
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            request_id=req_id,
            method=request.method,
            path=request.path,
        )

    @app.after_request
    def _attach_request_id(response: Response) -> Response:
        req_id = get_request_id()
        if req_id:
            response.headers[REQUEST_ID_HEADER] = req_id
        return response
