"""Identity domain errors."""

from app.shared.errors import ValidationError


class InvalidWorkspaceName(ValidationError):
    code = "invalid_workspace_name"
