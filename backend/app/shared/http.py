"""HTTP helpers shared by every context's infra/http layer."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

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
