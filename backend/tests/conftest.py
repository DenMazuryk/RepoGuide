from collections.abc import AsyncIterator

import httpx
import pytest

from app.main import create_app
from app.shared.events import bus


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=create_app())
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    bus.clear()
