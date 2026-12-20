"""One suite for every RepositoryRepository implementation: the unit-test fake and Postgres.

If the fake drifts from the adapter (filtering, ordering), this fails, instead of unit tests
staying green while prod behaves differently (LOG.md step 7).
Created by /feature-scaffold (test_repository_contract.py.tmpl).
Add a test here for every port method and rule.
"""

import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncConnection

from app.sources.domain.errors import RepositoryAlreadyConnected
from app.sources.domain.ports import RepositoryRepository
from app.sources.domain.repository import Repository
from app.sources.infra.postgres.repository_repo import PostgresRepositoryRepository
from tests.unit.fakes import FakeRepositoryRepository

pytestmark = pytest.mark.integration

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)

IMPLEMENTATIONS: dict[str, Callable[[AsyncConnection], RepositoryRepository]] = {
    "fake": lambda _conn: FakeRepositoryRepository(),
    "postgres": PostgresRepositoryRepository,
}


@pytest.fixture(params=sorted(IMPLEMENTATIONS))
def repo(request: pytest.FixtureRequest, db_conn: AsyncConnection) -> RepositoryRepository:
    return IMPLEMENTATIONS[request.param](db_conn)


def make(owner_id: uuid.UUID, created_at: datetime = NOW) -> Repository:
    # A fresh workspace and repo name each time, so only the tests below create duplicates.
    return Repository.connect(
        uuid.uuid4(), f"octocat/repo-{uuid.uuid4().hex[:8]}", "main", owner_id, created_at
    )


async def test_added_item_is_listed_for_its_owner(repo: RepositoryRepository) -> None:
    owner_id = uuid.uuid4()
    item = make(owner_id)

    await repo.add(item)

    assert await repo.list_connected_by(owner_id) == [item]


async def test_list_filters_by_owner_and_orders_oldest_first(repo: RepositoryRepository) -> None:
    owner_id = uuid.uuid4()
    newer = make(owner_id, NOW + timedelta(minutes=1))
    older = make(owner_id, NOW)
    others = make(uuid.uuid4(), NOW)
    for item in (newer, older, others):
        await repo.add(item)

    assert await repo.list_connected_by(owner_id) == [older, newer]


async def test_same_created_at_is_ordered_by_id(repo: RepositoryRepository) -> None:
    owner_id = uuid.uuid4()
    items = [make(owner_id, NOW) for _ in range(3)]
    for item in items:
        await repo.add(item)

    assert await repo.list_connected_by(owner_id) == sorted(items, key=lambda i: i.id)


async def test_list_for_owner_without_items_is_empty(repo: RepositoryRepository) -> None:
    assert await repo.list_connected_by(uuid.uuid4()) == []


async def test_duplicate_full_name_in_a_workspace_is_rejected_case_insensitively(
    repo: RepositoryRepository,
) -> None:
    workspace_id = uuid.uuid4()
    await repo.add(Repository.connect(workspace_id, "octocat/hello", "main", uuid.uuid4(), NOW))

    with pytest.raises(RepositoryAlreadyConnected):
        await repo.add(Repository.connect(workspace_id, "OctoCat/HELLO", "dev", uuid.uuid4(), NOW))


async def test_same_full_name_in_another_workspace_is_allowed(repo: RepositoryRepository) -> None:
    user_id = uuid.uuid4()
    first = Repository.connect(uuid.uuid4(), "octocat/hello", "main", user_id, NOW)
    second = Repository.connect(uuid.uuid4(), "octocat/hello", "main", user_id, NOW)

    await repo.add(first)
    await repo.add(second)

    assert len(await repo.list_connected_by(user_id)) == 2
