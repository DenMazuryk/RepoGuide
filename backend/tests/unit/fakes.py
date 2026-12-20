"""In-memory fakes of domain ports, for unit tests of app/ use cases."""

import uuid

from app.identity.domain.workspace import Workspace


class FakeWorkspaceRepository:
    def __init__(self) -> None:
        self.items: list[Workspace] = []

    async def add(self, workspace: Workspace) -> None:
        self.items.append(workspace)

    async def list_by_owner(self, owner_id: uuid.UUID) -> list[Workspace]:
        owned = [w for w in self.items if w.owner_id == owner_id]
        return sorted(owned, key=lambda w: (w.created_at, w.id))
