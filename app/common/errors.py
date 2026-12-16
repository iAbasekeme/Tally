"""RFC 7807 (application/problem+json) error handling.

Flask idiom: `@app.errorhandler(...)` acts like a NestJS global ExceptionFilter,
converting domain and HTTP exceptions into a consistent JSON response shape.
"""

from __future__ import annotations

from typing import Any

import structlog
from flask import Flask, Response, jsonify
from werkzeug.exceptions import HTTPException

from app.common.request_id import get_request_id

PROBLEM_CONTENT_TYPE = "application/problem+json"
PROBLEM_BASE_URI = "https://tally.api/errors"

logger = structlog.get_logger(__name__)


class TallyError(Exception):
    """Base domain exception mapped to RFC 7807 problem+json."""

    status_code: int = 400
    error_code: str = "bad-request"
    title: str = "Bad Request"

    def __init__(
        self,
        detail: str,
        *,
        status_code: int | None = None,
        error_code: str | None = None,
        title: str | None = None,
        extra: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(detail)
        self.detail = detail
        if status_code is not None:
            self.status_code = status_code
        if error_code is not None:
            self.error_code = error_code
        if title is not None:
            self.title = title
        self.extra = extra or {}


def _problem_response(
    *,
    status: int,
    error_code: str,
    title: str,
    detail: str,
    extra: dict[str, Any] | None = None,
) -> Response:
    payload: dict[str, Any] = {
        "type": f"{PROBLEM_BASE_URI}/{error_code}",
        "title": title,
        "status": status,
        "detail": detail,
        "request_id": get_request_id(),
    }
    if extra:
        payload.update(extra)

    response = jsonify(payload)
    response.status_code = status
    response.mimetype = PROBLEM_CONTENT_TYPE
    return response


def register_error_handlers(app: Flask) -> None:
    """Register global RFC 7807 handlers for domain, HTTP, and unexpected errors."""

    @app.errorhandler(TallyError)
    def _handle_tally_error(exc: TallyError) -> Response:
        logger.warning(
            "domain.error",
            error_code=exc.error_code,
            status=exc.status_code,
            detail=exc.detail,
        )
        return _problem_response(
            status=exc.status_code,
            error_code=exc.error_code,
            title=exc.title,
            detail=exc.detail,
            extra=exc.extra,
        )

    @app.errorhandler(HTTPException)
    def _handle_http_exception(exc: HTTPException) -> Response:
        status = exc.code or 500
        title = exc.name or "HTTP Error"
        error_code = title.lower().replace(" ", "-")
        detail = exc.description or title
        return _problem_response(
            status=status,
            error_code=error_code,
            title=title,
            detail=detail,
        )

    @app.errorhandler(Exception)
    def _handle_unexpected_error(exc: Exception) -> Response:
        logger.exception("unhandled.error", error=str(exc))
        return _problem_response(
            status=500,
            error_code="internal-server-error",
            title="Internal Server Error",
            detail="An unexpected error occurred.",
        )
