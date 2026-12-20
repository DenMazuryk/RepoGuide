"""Identity use cases."""

import uuid
from collections.abc import Callable
from datetime import UTC, datetime

from app.identity.domain.repository import WorkspaceRepository
from app.identity.domain.workspace import Workspace

Clock = Callable[[], datetime]


def utc_now() -> datetime:
    return datetime.now(UTC)


class CreateWorkspace:
    def __init__(self, workspaces: WorkspaceRepository, clock: Clock = utc_now) -> None:
        self._workspaces = workspaces
        self._clock = clock

    async def __call__(self, name: str, owner_id: uuid.UUID) -> Workspace:
        workspace = Workspace.create(name, owner_id, self._clock())
        await self._workspaces.add(workspace)
        return workspace


class ListWorkspaces:
    def __init__(self, workspaces: WorkspaceRepository) -> None:
        self._workspaces = workspaces

    async def __call__(self, owner_id: uuid.UUID) -> list[Workspace]:
        return await self._workspaces.list_by_owner(owner_id)
