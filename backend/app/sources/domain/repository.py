"""Repository: a connected GitHub repo (the glossary term, not the persistence pattern)."""

import re
import uuid
from dataclasses import dataclass
from datetime import datetime

from app.sources.domain.errors import InvalidDefaultBranch, InvalidRepositoryFullName

# GitHub limits: owner 1-39 chars (letters, digits, hyphens; no leading hyphen), name 1-100 chars.
REPOSITORY_FULL_NAME_MAX_LENGTH = 140
REPOSITORY_DEFAULT_BRANCH_MAX_LENGTH = 255

_FULL_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9._-]{1,100}$")


@dataclass(frozen=True)
class RepositoryFullName:
    """`owner/name` of a GitHub repo, trimmed. Case is kept as given."""

    value: str

    def __post_init__(self) -> None:
        trimmed = self.value.strip()
        name = trimmed.partition("/")[2]
        if not _FULL_NAME_RE.fullmatch(trimmed) or name in {".", ".."}:
            raise InvalidRepositoryFullName(
                "Repository must be given as `owner/name`, e.g. `octocat/hello-world`."
            )
        object.__setattr__(self, "value", trimmed)

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class RepositoryDefaultBranch:
    """The branch that gets indexed: trimmed, 1-255 chars, no whitespace."""

    value: str

    def __post_init__(self) -> None:
        trimmed = self.value.strip()
        if not trimmed:
            raise InvalidDefaultBranch("Default branch must not be empty.")
        if len(trimmed) > REPOSITORY_DEFAULT_BRANCH_MAX_LENGTH:
            raise InvalidDefaultBranch(
                f"Default branch must be at most {REPOSITORY_DEFAULT_BRANCH_MAX_LENGTH} characters."
            )
        if any(ch.isspace() for ch in trimmed):
            raise InvalidDefaultBranch("Default branch must not contain whitespace.")
        object.__setattr__(self, "value", trimmed)

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class Repository:
    id: uuid.UUID
    workspace_id: uuid.UUID
    full_name: RepositoryFullName
    default_branch: RepositoryDefaultBranch
    connected_by: uuid.UUID
    connected_at: datetime

    @classmethod
    def connect(
        cls,
        workspace_id: uuid.UUID,
        full_name: str,
        default_branch: str,
        connected_by: uuid.UUID,
        now: datetime,
    ) -> "Repository":
        return cls(
            id=uuid.uuid4(),
            workspace_id=workspace_id,
            full_name=RepositoryFullName(full_name),
            default_branch=RepositoryDefaultBranch(default_branch),
            connected_by=connected_by,
            connected_at=now,
        )
