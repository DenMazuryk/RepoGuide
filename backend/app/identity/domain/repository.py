"""Persistence ports of the identity context. Adapters live in infra/postgres."""

import uuid
from typing import Protocol

from app.identity.domain.workspace import Workspace


class WorkspaceRepository(Protocol):
    async def add(self, workspace: Workspace) -> None: ...

    async def list_by_owner(self, owner_id: uuid.UUID) -> list[Workspace]: ...
