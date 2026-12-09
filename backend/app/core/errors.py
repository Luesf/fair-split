"""RFC 9457 Problem Details for every error response (ARCHITECTURE.md section 11)."""

import logging
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.request_id import REQUEST_ID_HEADER, get_request_id
from app.services import errors

logger = logging.getLogger(__name__)

PROBLEM_CONTENT_TYPE = "application/problem+json"

# One place that decides the status code for each named service error.
_SERVICE_ERROR_STATUS: dict[type[errors.ServiceError], HTTPStatus] = {
    errors.BillNotFound: HTTPStatus.NOT_FOUND,
    errors.ItemNotFound: HTTPStatus.NOT_FOUND,
    errors.ParticipantNotFound: HTTPStatus.NOT_FOUND,
    errors.BillExpired: HTTPStatus.GONE,
    errors.NotAuthenticated: HTTPStatus.UNAUTHORIZED,
    errors.NotAllowed: HTTPStatus.FORBIDDEN,
    errors.BillLocked: HTTPStatus.CONFLICT,
    errors.NameTaken: HTTPStatus.CONFLICT,
    errors.NameAlreadyPicked: HTTPStatus.CONFLICT,
    errors.IdempotencyKeyReused: HTTPStatus.CONFLICT,
    errors.VersionConflict: HTTPStatus.CONFLICT,
    errors.AmountsDoNotAddUp: HTTPStatus.UNPROCESSABLE_CONTENT,
    errors.TooManyParticipants: HTTPStatus.UNPROCESSABLE_CONTENT,
    errors.PaymentsDoNotAddUp: HTTPStatus.UNPROCESSABLE_CONTENT,
    errors.InvalidEdit: HTTPStatus.UNPROCESSABLE_CONTENT,
    errors.UnreadableImage: HTTPStatus.BAD_REQUEST,
    errors.ImageTooLarge: HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
    errors.UnsupportedImageType: HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
    errors.NotAReceipt: HTTPStatus.UNPROCESSABLE_CONTENT,
    errors.TooManyExtractions: HTTPStatus.TOO_MANY_REQUESTS,
    errors.ExtractionFailed: HTTPStatus.BAD_GATEWAY,
}


def problem_response(
    status: HTTPStatus, detail: str, type_: str = "about:blank", **extra: Any
) -> JSONResponse:
    body = {
        "type": type_,
        "title": status.phrase,
        "status": status.value,
        "detail": detail,
        "request_id": get_request_id(),
        **extra,
    }
    return JSONResponse(body, status_code=status.value, media_type=PROBLEM_CONTENT_TYPE)


def _type_slug(error: errors.ServiceError) -> str:
    # BillNotFound -> /problems/bill-not-found
    name = type(error).__name__
    slug = "".join(f"-{c.lower()}" if c.isupper() else c for c in name).lstrip("-")
    return f"/problems/{slug}"


async def _service_error(_: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, errors.ServiceError):
        raise exc
    status = _SERVICE_ERROR_STATUS.get(type(exc), HTTPStatus.BAD_REQUEST)
    response = problem_response(status, exc.detail, _type_slug(exc))
    if status == HTTPStatus.UNAUTHORIZED:
        # RFC 9110: a 401 says which authentication scheme to use.
        response.headers["WWW-Authenticate"] = "Bearer"
    if isinstance(exc, errors.TooManyExtractions):
        response.headers["Retry-After"] = str(exc.retry_after_seconds)
    return response


async def _validation_error(_: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, RequestValidationError):
        raise exc
    # Return where and what, but never the submitted value (it could be personal data).
    field_errors = [
        {"location": [str(part) for part in e["loc"]], "message": e["msg"]} for e in exc.errors()
    ]
    return problem_response(
        HTTPStatus.UNPROCESSABLE_CONTENT,
        "The request is not valid.",
        "/problems/validation-error",
        errors=field_errors,
    )


async def _http_error(_: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, StarletteHTTPException):
        raise exc
    status = HTTPStatus(exc.status_code)
    detail = exc.detail if isinstance(exc.detail, str) else status.description
    response = problem_response(status, detail)
    if exc.headers:
        response.headers.update(exc.headers)
    return response


async def _unexpected_error(_: Request, exc: Exception) -> JSONResponse:
    # The traceback goes to the logs; the client only gets the request ID.
    logger.exception("Unhandled error", exc_info=exc)
    response = problem_response(
        HTTPStatus.INTERNAL_SERVER_ERROR, "Something went wrong. Quote the request ID for help."
    )
    # This handler runs outside RequestIdMiddleware, so it adds the header itself.
    response.headers[REQUEST_ID_HEADER] = get_request_id()
    return response


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(errors.ServiceError, _service_error)
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(StarletteHTTPException, _http_error)
    app.add_exception_handler(Exception, _unexpected_error)
