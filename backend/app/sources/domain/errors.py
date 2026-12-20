"""Sources domain errors."""

from app.shared.errors import ConflictError, ValidationError


class InvalidRepositoryFullName(ValidationError):
    code = "invalid_repository_full_name"


class InvalidDefaultBranch(ValidationError):
    code = "invalid_default_branch"


class RepositoryAlreadyConnected(ConflictError):
    code = "repository_already_connected"
