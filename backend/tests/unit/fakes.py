"""In-memory fakes of domain ports, for unit tests of app/ use cases."""

import uuid

from app.identity.domain.workspace import Workspace
from app.shared.events import Event
from app.sources.domain.errors import RepositoryAlreadyConnected
from app.sources.domain.repository import Repository


class RecordingPublisher:
    """Stands in for `bus.publish`; keeps every published event in order."""

    def __init__(self) -> None:
        self.events: list[Event] = []

    async def __call__(self, event: Event) -> None:
        self.events.append(event)


class FakeWorkspaceRepository:
    def __init__(self) -> None:
        self.items: list[Workspace] = []

    async def add(self, workspace: Workspace) -> None:
        self.items.append(workspace)

    async def list_by_owner(self, owner_id: uuid.UUID) -> list[Workspace]:
        owned = [w for w in self.items if w.owner_id == owner_id]
        return sorted(owned, key=lambda w: (w.created_at, w.id))


class FakeRepositoryRepository:
    def __init__(self) -> None:
        self.items: list[Repository] = []

    async def add(self, repository: Repository) -> None:
        key = (repository.workspace_id, repository.full_name.value.lower())
        if any((r.workspace_id, r.full_name.value.lower()) == key for r in self.items):
            raise RepositoryAlreadyConnected(
                f"{repository.full_name} is already connected to this workspace."
            )
        self.items.append(repository)

    async def list_connected_by(self, user_id: uuid.UUID) -> list[Repository]:
        connected = [r for r in self.items if r.connected_by == user_id]
        return sorted(connected, key=lambda r: (r.connected_at, r.id))
