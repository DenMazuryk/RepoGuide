import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.identity.app.service import CreateWorkspace, ListWorkspaces
from app.identity.domain.errors import InvalidWorkspaceName
from app.identity.domain.workspace import WorkspaceName
from tests.unit.fakes import FakeWorkspaceRepository

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)


async def test_create_workspace_stores_and_returns_it() -> None:
    repo = FakeWorkspaceRepository()
    owner_id = uuid.uuid4()
    create = CreateWorkspace(repo, clock=lambda: NOW)

    workspace = await create(" Platform ", owner_id)

    assert workspace.name == WorkspaceName("Platform")
    assert workspace.owner_id == owner_id
    assert workspace.created_at == NOW
    assert repo.items == [workspace]


async def test_create_workspace_with_invalid_name_stores_nothing() -> None:
    repo = FakeWorkspaceRepository()
    create = CreateWorkspace(repo, clock=lambda: NOW)

    with pytest.raises(InvalidWorkspaceName):
        await create("   ", uuid.uuid4())

    assert repo.items == []


async def test_default_clock_is_timezone_aware() -> None:
    repo = FakeWorkspaceRepository()

    workspace = await CreateWorkspace(repo)("Platform", uuid.uuid4())

    assert workspace.created_at.tzinfo is not None


async def test_list_workspaces_returns_only_the_owners_oldest_first() -> None:
    repo = FakeWorkspaceRepository()
    owner_id = uuid.uuid4()
    times = iter([NOW + timedelta(minutes=1), NOW, NOW])
    create = CreateWorkspace(repo, clock=lambda: next(times))
    newer = await create("Newer", owner_id)
    older = await create("Older", owner_id)
    await create("Other", uuid.uuid4())

    assert await ListWorkspaces(repo)(owner_id) == [older, newer]


async def test_list_workspaces_for_owner_without_any_is_empty() -> None:
    assert await ListWorkspaces(FakeWorkspaceRepository())(uuid.uuid4()) == []
