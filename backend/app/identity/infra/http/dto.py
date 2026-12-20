"""Request and response bodies of the identity HTTP API."""

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.identity.domain.workspace import Workspace


class CreateWorkspaceRequest(BaseModel):
    # Length and blank checks live in the domain (WorkspaceName), not here.
    name: str


class WorkspaceResponse(BaseModel):
    id: uuid.UUID
    name: str
    owner_id: uuid.UUID
    created_at: datetime

    @classmethod
    def from_domain(cls, workspace: Workspace) -> "WorkspaceResponse":
        return cls(
            id=workspace.id,
            name=workspace.name.value,
            owner_id=workspace.owner_id,
            created_at=workspace.created_at,
        )
