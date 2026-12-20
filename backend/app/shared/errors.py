"""Base error types. Every domain error in a bounded context subclasses one of these."""


class AppError(Exception):
    """Base for expected, user-facing errors."""

    code = "app_error"

    def __init__(self, message: str = "") -> None:
        super().__init__(message or self.code)
        self.message = message or self.code


class NotFoundError(AppError):
    code = "not_found"


class ConflictError(AppError):
    code = "conflict"


class ValidationError(AppError):
    code = "validation_error"


class ForbiddenError(AppError):
    code = "forbidden"


class UnauthorizedError(AppError):
    code = "unauthorized"
