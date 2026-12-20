"""Guards one entity's shape across its copies: domain limits, migration (DB), Core Table.

Catches the drift LOG.md steps 4–5 warned about: a varchar length restating the domain's limit
by hand, and the Table in infra/postgres restating the migration.
Created by /feature-scaffold (test_table_matches_db.py.tmpl).
"""

import re

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.sources.domain import repository as domain
from app.sources.infra.postgres.repository_repo import repositories

pytestmark = pytest.mark.integration

# Domain limits are named <ENTITY>_<FIELD>_MAX_LENGTH: WORKSPACE_NAME_MAX_LENGTH -> name.
LIMIT_RE = re.compile(r"^REPOSITORY_(?P<field>\w+)_MAX_LENGTH$")
DOMAIN_LIMITS = {
    m.group("field").lower(): value
    for name, value in vars(domain).items()
    if (m := LIMIT_RE.match(name)) and isinstance(value, int)
}


async def columns_in_db(conn: AsyncConnection) -> dict[str, tuple[bool, int | None]]:
    result = await conn.execute(
        text(
            "SELECT column_name, is_nullable, character_maximum_length "
            "FROM information_schema.columns WHERE table_name = :table"
        ),
        {"table": "repositories"},
    )
    return {r.column_name: (r.is_nullable == "YES", r.character_maximum_length) for r in result}


async def test_repositories_table_matches_the_database(db_conn: AsyncConnection) -> None:
    in_db = await columns_in_db(db_conn)

    assert set(in_db) == {column.name for column in repositories.columns}
    for column in repositories.columns:
        nullable, max_length = in_db[column.name]
        assert nullable == column.nullable, column.name
        length = getattr(column.type, "length", None)
        if length is not None:
            assert max_length == length, column.name


async def test_domain_limits_match_the_database_and_table(db_conn: AsyncConnection) -> None:
    in_db = await columns_in_db(db_conn)

    for field, limit in DOMAIN_LIMITS.items():
        assert field in in_db, f"domain limit for `{field}` but no such column"
        assert in_db[field][1] == limit, f"`{field}`: domain {limit}, DB {in_db[field][1]}"
        assert getattr(repositories.c[field].type, "length", None) == limit, f"`{field}` in Table"
