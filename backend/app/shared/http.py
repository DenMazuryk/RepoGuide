"""HTTP helpers shared by every context's infra/http layer."""

import uuid
from typing import Annotated

from fastapi import Depends, FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncConnection

from app.shared.db import get_connection
from app.shared.errors import (
    AppError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    ValidationError,
)

STATUS_BY_ERROR: dict[type[AppError], int] = {
    NotFoundError: 404,
    ConflictError: 409,
    ValidationError: 422,
    ForbiddenError: 403,
    UnauthorizedError: 401,
}


def status_for(error: AppError) -> int:
    for error_type, status in STATUS_BY_ERROR.items():
        if isinstance(error, error_type):
            return status
    return 400


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=status_for(exc),
            content={"error": {"code": exc.code, "message": exc.message}},
        )

    @app.exception_handler(RequestValidationError)
    async def handle_request_validation_error(
        _: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """Malformed bodies (missing field, bad UUID) use the same error shape as AppError."""
        problems = "; ".join(
            f"{'.'.join(str(part) for part in err['loc'] if part != 'body')}: {err['msg']}"
            for err in exc.errors()
        )
        return JSONResponse(
            status_code=422,
            content={"error": {"code": "invalid_request", "message": problems}},
        )


async def get_current_user_id(
    x_user_id: Annotated[str | None, Header()] = None,
) -> uuid.UUID:
    """Stub until GitHub sign-in lands: the caller's user id comes from the X-User-Id header."""
    if x_user_id is None:
        raise UnauthorizedError("Missing X-User-Id header.")
    try:
        return uuid.UUID(x_user_id)
    except ValueError as exc:
        raise UnauthorizedError("X-User-Id must be a UUID.") from exc


# Annotated dependencies for every context's infra/http routers.
Connection = Annotated[AsyncConnection, Depends(get_connection)]
CurrentUserId = Annotated[uuid.UUID, Depends(get_current_user_id)]
