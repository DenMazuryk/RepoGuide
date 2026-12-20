"""Sources use cases."""

import uuid
from collections.abc import Callable
from datetime import UTC, datetime

from app.shared.events import Publish, RepositoryConnected
from app.sources.domain.ports import RepositoryRepository
from app.sources.domain.repository import Repository

Clock = Callable[[], datetime]


def utc_now() -> datetime:
    return datetime.now(UTC)


class ConnectRepository:
    def __init__(
        self, repositories: RepositoryRepository, publish: Publish, clock: Clock = utc_now
    ) -> None:
        self._repositories = repositories
        self._publish = publish
        self._clock = clock

    async def __call__(
        self,
        workspace_id: uuid.UUID,
        full_name: str,
        default_branch: str,
        user_id: uuid.UUID,
    ) -> Repository:
        repository = Repository.connect(
            workspace_id, full_name, default_branch, user_id, self._clock()
        )
        await self._repositories.add(repository)
        # Published before the request's transaction commits: see "Open items" in README.md.
        await self._publish(
            RepositoryConnected(
                repository_id=repository.id,
                workspace_id=repository.workspace_id,
                full_name=repository.full_name.value,
                default_branch=repository.default_branch.value,
                connected_at=repository.connected_at,
            )
        )
        return repository


class ListConnectedRepositories:
    def __init__(self, repositories: RepositoryRepository) -> None:
        self._repositories = repositories

    async def __call__(self, user_id: uuid.UUID) -> list[Repository]:
        return await self._repositories.list_connected_by(user_id)
