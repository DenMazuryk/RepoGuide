"""Request and response bodies of the sources HTTP API."""

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.sources.domain.repository import Repository


class ConnectRepositoryRequest(BaseModel):
    # Format and length checks live in the domain (RepositoryFullName, RepositoryDefaultBranch).
    workspace_id: uuid.UUID
    full_name: str
    default_branch: str


class RepositoryResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    full_name: str
    default_branch: str
    connected_by: uuid.UUID
    connected_at: datetime

    @classmethod
    def from_domain(cls, repository: Repository) -> "RepositoryResponse":
        return cls(
            id=repository.id,
            workspace_id=repository.workspace_id,
            full_name=repository.full_name.value,
            default_branch=repository.default_branch.value,
            connected_by=repository.connected_by,
            connected_at=repository.connected_at,
        )
