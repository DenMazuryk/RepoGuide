import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.sources.app.service import ConnectRepository, ListConnectedRepositories
from app.sources.domain.errors import (
    InvalidDefaultBranch,
    InvalidRepositoryFullName,
    RepositoryAlreadyConnected,
)
from app.sources.domain.repository import RepositoryDefaultBranch, RepositoryFullName
from tests.unit.fakes import FakeRepositoryRepository

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)


async def test_connect_stores_and_returns_the_repository() -> None:
    repo = FakeRepositoryRepository()
    workspace_id, user_id = uuid.uuid4(), uuid.uuid4()
    connect = ConnectRepository(repo, clock=lambda: NOW)

    repository = await connect(workspace_id, " octocat/hello ", " main ", user_id)

    assert repository.full_name == RepositoryFullName("octocat/hello")
    assert repository.default_branch == RepositoryDefaultBranch("main")
    assert repository.workspace_id == workspace_id
    assert repository.connected_by == user_id
    assert repository.connected_at == NOW
    assert repo.items == [repository]


@pytest.mark.parametrize(
    ("full_name", "branch", "error"),
    [("nope", "main", InvalidRepositoryFullName), ("octocat/hello", " ", InvalidDefaultBranch)],
)
async def test_connect_with_invalid_input_stores_nothing(
    full_name: str, branch: str, error: type[Exception]
) -> None:
    repo = FakeRepositoryRepository()

    with pytest.raises(error):
        await ConnectRepository(repo, clock=lambda: NOW)(
            uuid.uuid4(), full_name, branch, uuid.uuid4()
        )

    assert repo.items == []


async def test_connecting_the_same_repo_twice_is_rejected() -> None:
    repo = FakeRepositoryRepository()
    workspace_id = uuid.uuid4()
    connect = ConnectRepository(repo, clock=lambda: NOW)
    await connect(workspace_id, "octocat/hello", "main", uuid.uuid4())

    with pytest.raises(RepositoryAlreadyConnected):
        await connect(workspace_id, "OCTOCAT/hello", "main", uuid.uuid4())

    assert len(repo.items) == 1


async def test_default_clock_is_timezone_aware() -> None:
    repository = await ConnectRepository(FakeRepositoryRepository())(
        uuid.uuid4(), "octocat/hello", "main", uuid.uuid4()
    )

    assert repository.connected_at.tzinfo is not None


async def test_list_returns_only_the_users_repositories_oldest_first() -> None:
    repo = FakeRepositoryRepository()
    user_id, workspace_id = uuid.uuid4(), uuid.uuid4()
    times = iter([NOW + timedelta(minutes=1), NOW, NOW])
    connect = ConnectRepository(repo, clock=lambda: next(times))
    newer = await connect(workspace_id, "octocat/newer", "main", user_id)
    older = await connect(workspace_id, "octocat/older", "main", user_id)
    await connect(workspace_id, "octocat/other", "main", uuid.uuid4())

    assert await ListConnectedRepositories(repo)(user_id) == [older, newer]


async def test_list_for_user_without_repositories_is_empty() -> None:
    assert await ListConnectedRepositories(FakeRepositoryRepository())(uuid.uuid4()) == []
