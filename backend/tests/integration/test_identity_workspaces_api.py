import uuid
from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncConnection

from app.identity.infra.http.handler import get_connection
from app.main import create_app
from app.shared.db import get_engine
from app.shared.events import bus

pytestmark = pytest.mark.integration


@pytest.fixture
async def api() -> AsyncIterator[httpx.AsyncClient]:
    """API client whose requests share one connection, rolled back after the test."""
    engine = get_engine()
    async with engine.connect() as conn:
        transaction = await conn.begin()

        async def test_connection() -> AsyncIterator[AsyncConnection]:
            async with conn.begin_nested():
                yield conn

        app = create_app()
        app.dependency_overrides[get_connection] = test_connection
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            yield client
        await transaction.rollback()
    await engine.dispose()
    bus.clear()


def as_user(user_id: uuid.UUID) -> dict[str, str]:
    return {"X-User-Id": str(user_id)}


async def test_create_workspace_returns_201_with_body(api: httpx.AsyncClient) -> None:
    user_id = uuid.uuid4()

    response = await api.post("/workspaces", json={"name": " Platform "}, headers=as_user(user_id))

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Platform"
    assert body["owner_id"] == str(user_id)
    uuid.UUID(body["id"])
    assert body["created_at"]


async def test_created_workspaces_are_listed_for_their_owner_only(
    api: httpx.AsyncClient,
) -> None:
    alice, bob = uuid.uuid4(), uuid.uuid4()
    first = (await api.post("/workspaces", json={"name": "A1"}, headers=as_user(alice))).json()
    second = (await api.post("/workspaces", json={"name": "A2"}, headers=as_user(alice))).json()
    await api.post("/workspaces", json={"name": "B1"}, headers=as_user(bob))

    response = await api.get("/workspaces", headers=as_user(alice))

    assert response.status_code == 200
    assert [w["id"] for w in response.json()] == [first["id"], second["id"]]


async def test_list_is_empty_for_user_without_workspaces(api: httpx.AsyncClient) -> None:
    response = await api.get("/workspaces", headers=as_user(uuid.uuid4()))

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("name", ["", "   ", "a" * 81])
async def test_invalid_name_returns_422_error_body(api: httpx.AsyncClient, name: str) -> None:
    user_id = uuid.uuid4()

    response = await api.post("/workspaces", json={"name": name}, headers=as_user(user_id))

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_workspace_name"
    assert (await api.get("/workspaces", headers=as_user(user_id))).json() == []


@pytest.mark.parametrize("headers", [{}, {"X-User-Id": "not-a-uuid"}])
async def test_missing_or_bad_user_header_returns_401(
    api: httpx.AsyncClient, headers: dict[str, str]
) -> None:
    post = await api.post("/workspaces", json={"name": "Platform"}, headers=headers)
    get = await api.get("/workspaces", headers=headers)

    for response in (post, get):
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "unauthorized"
