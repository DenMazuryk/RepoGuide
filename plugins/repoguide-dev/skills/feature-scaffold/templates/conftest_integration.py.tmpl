"""Shared fixtures for integration and API tests; each test runs in a rolled-back transaction.

Created by /feature-scaffold (conftest_integration.py.tmpl). Extend it here;
don't copy fixtures into test files.
"""

from collections.abc import AsyncIterator, Callable

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncConnection

from app.main import create_app
from app.shared.db import get_engine
from app.shared.events import bus

ConnectionDependency = Callable[[], AsyncIterator[AsyncConnection]]
ApiClientFactory = Callable[..., httpx.AsyncClient]


@pytest.fixture
async def db_conn() -> AsyncIterator[AsyncConnection]:
    """A connection inside a transaction that is rolled back after the test."""
    engine = get_engine()
    async with engine.connect() as conn:
        transaction = await conn.begin()
        yield conn
        await transaction.rollback()
    await engine.dispose()


@pytest.fixture
async def make_api_client(db_conn: AsyncConnection) -> AsyncIterator[ApiClientFactory]:
    """make_api_client(<context>.infra.http.handler.get_connection, ...) -> client on db_conn.

    Each request runs in a SAVEPOINT on db_conn, so a failing request rolls back only its own work.
    """
    clients: list[httpx.AsyncClient] = []

    async def test_connection() -> AsyncIterator[AsyncConnection]:
        async with db_conn.begin_nested():
            yield db_conn

    def factory(*connection_dependencies: ConnectionDependency) -> httpx.AsyncClient:
        app = create_app()
        for dependency in connection_dependencies:
            app.dependency_overrides[dependency] = test_connection
        client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
        clients.append(client)
        return client

    yield factory
    for client in clients:
        await client.aclose()
    bus.clear()
