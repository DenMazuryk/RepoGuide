"""Workspace: a team that shares repositories."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from app.identity.domain.errors import InvalidWorkspaceName

WORKSPACE_NAME_MAX_LENGTH = 80


@dataclass(frozen=True)
class WorkspaceName:
    """A workspace's display name: trimmed, 1 to 80 characters."""

    value: str

    def __post_init__(self) -> None:
        trimmed = self.value.strip()
        if not trimmed:
            raise InvalidWorkspaceName("Workspace name must not be empty.")
        if len(trimmed) > WORKSPACE_NAME_MAX_LENGTH:
            raise InvalidWorkspaceName(
                f"Workspace name must be at most {WORKSPACE_NAME_MAX_LENGTH} characters."
            )
        object.__setattr__(self, "value", trimmed)

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class Workspace:
    id: uuid.UUID
    name: WorkspaceName
    owner_id: uuid.UUID
    created_at: datetime

    @classmethod
    def create(cls, name: str, owner_id: uuid.UUID, now: datetime) -> "Workspace":
        return cls(id=uuid.uuid4(), name=WorkspaceName(name), owner_id=owner_id, created_at=now)
