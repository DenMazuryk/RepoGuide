"""Postgres-only behaviour of PostgresRepositoryRepository. Shared rules: contract suite."""

import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy.ext.asyncio import AsyncConnection

from app.sources.domain.errors import RepositoryAlreadyConnected
from app.sources.domain.repository import Repository
from app.sources.infra.postgres.repository_repo import PostgresRepositoryRepository

pytestmark = pytest.mark.integration

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)


def connect(workspace_id: uuid.UUID, full_name: str, user_id: uuid.UUID) -> Repository:
    return Repository.connect(workspace_id, full_name, "main", user_id, NOW)


async def test_round_trip_keeps_every_field(db_conn: AsyncConnection) -> None:
    repo = PostgresRepositoryRepository(db_conn)
    user_id = uuid.uuid4()
    repository = Repository.connect(uuid.uuid4(), "Octocat/Hello", "develop", user_id, NOW)

    await repo.add(repository)

    assert await repo.list_connected_by(user_id) == [repository]


async def test_duplicate_full_name_in_workspace_is_rejected_case_insensitively(
    db_conn: AsyncConnection,
) -> None:
    repo = PostgresRepositoryRepository(db_conn)
    workspace_id, user_id = uuid.uuid4(), uuid.uuid4()
    await repo.add(connect(workspace_id, "octocat/hello", user_id))

    with pytest.raises(RepositoryAlreadyConnected):
        await repo.add(connect(workspace_id, "OctoCat/Hello", uuid.uuid4()))


async def test_same_full_name_in_another_workspace_is_allowed(db_conn: AsyncConnection) -> None:
    repo = PostgresRepositoryRepository(db_conn)
    user_id = uuid.uuid4()
    first = connect(uuid.uuid4(), "octocat/hello", user_id)
    second = connect(uuid.uuid4(), "octocat/hello", user_id)

    await repo.add(first)
    await repo.add(second)

    assert {r.id for r in await repo.list_connected_by(user_id)} == {first.id, second.id}


async def test_transaction_stays_usable_after_a_duplicate(db_conn: AsyncConnection) -> None:
    repo = PostgresRepositoryRepository(db_conn)
    workspace_id, user_id = uuid.uuid4(), uuid.uuid4()
    original = connect(workspace_id, "octocat/hello", user_id)
    await repo.add(original)
    with pytest.raises(RepositoryAlreadyConnected):
        await repo.add(connect(workspace_id, "octocat/hello", user_id))

    later = connect(workspace_id, "octocat/other", user_id)
    await repo.add(later)

    assert await repo.list_connected_by(user_id) == sorted([original, later], key=lambda r: r.id)
