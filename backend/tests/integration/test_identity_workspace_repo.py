import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection

from app.identity.domain.repository import WorkspaceRepository
from app.identity.domain.workspace import Workspace
from app.identity.infra.postgres.workspace_repo import PostgresWorkspaceRepository
from app.shared.db import get_engine

pytestmark = pytest.mark.integration

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)


@pytest.fixture
async def conn() -> AsyncIterator[AsyncConnection]:
    """A connection inside a transaction that is rolled back, so tests leave no rows."""
    engine = get_engine()
    async with engine.connect() as connection:
        transaction = await connection.begin()
        yield connection
        await transaction.rollback()
    await engine.dispose()


@pytest.fixture
def repo(conn: AsyncConnection) -> WorkspaceRepository:
    return PostgresWorkspaceRepository(conn)


async def test_added_workspace_is_listed_for_its_owner(repo: WorkspaceRepository) -> None:
    owner_id = uuid.uuid4()
    workspace = Workspace.create("Platform", owner_id, NOW)

    await repo.add(workspace)

    assert await repo.list_by_owner(owner_id) == [workspace]


async def test_list_returns_only_the_owners_workspaces_oldest_first(
    repo: WorkspaceRepository,
) -> None:
    owner_id = uuid.uuid4()
    newer = Workspace.create("Newer", owner_id, NOW + timedelta(minutes=1))
    older = Workspace.create("Older", owner_id, NOW)
    someone_elses = Workspace.create("Other", uuid.uuid4(), NOW)
    for workspace in (newer, older, someone_elses):
        await repo.add(workspace)

    assert await repo.list_by_owner(owner_id) == [older, newer]


async def test_list_for_owner_without_workspaces_is_empty(repo: WorkspaceRepository) -> None:
    assert await repo.list_by_owner(uuid.uuid4()) == []


async def test_duplicate_id_is_rejected(conn: AsyncConnection, repo: WorkspaceRepository) -> None:
    workspace = Workspace.create("Platform", uuid.uuid4(), NOW)
    await repo.add(workspace)

    with pytest.raises(IntegrityError):
        async with conn.begin_nested():
            await repo.add(workspace)
