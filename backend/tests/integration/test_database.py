import pytest
from sqlalchemy import text

from app.shared.db import get_engine

pytestmark = pytest.mark.integration


async def test_database_is_reachable_and_pgvector_is_installed() -> None:
    engine = get_engine()
    async with engine.connect() as conn:
        one = await conn.scalar(text("SELECT 1"))
        vector = await conn.scalar(
            text("SELECT extname FROM pg_extension WHERE extname = 'vector'")
        )
    await engine.dispose()

    assert one == 1
    assert vector == "vector"
