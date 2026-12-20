"""Postgres adapter for the RepositoryRepository port.

Works on a connection the caller owns, so the caller decides the transaction boundary.
"""

import uuid

from sqlalchemy import Column, DateTime, MetaData, String, Table, insert, select
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.engine import RowMapping
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection

from app.sources.domain.errors import RepositoryAlreadyConnected
from app.sources.domain.repository import (
    REPOSITORY_DEFAULT_BRANCH_MAX_LENGTH,
    REPOSITORY_FULL_NAME_MAX_LENGTH,
    Repository,
    RepositoryDefaultBranch,
    RepositoryFullName,
)

metadata = MetaData()

UNIQUE_FULL_NAME_INDEX = "ux_repositories_workspace_id_full_name"

# Mirrors migration 0003. The schema itself is owned by Alembic, not by this definition.
repositories = Table(
    "repositories",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("workspace_id", UUID(as_uuid=True), nullable=False),
    Column("full_name", String(REPOSITORY_FULL_NAME_MAX_LENGTH), nullable=False),
    Column("default_branch", String(REPOSITORY_DEFAULT_BRANCH_MAX_LENGTH), nullable=False),
    Column("connected_by", UUID(as_uuid=True), nullable=False),
    Column("connected_at", DateTime(timezone=True), nullable=False),
)


class PostgresRepositoryRepository:
    def __init__(self, conn: AsyncConnection) -> None:
        self._conn = conn

    async def add(self, repository: Repository) -> None:
        statement = insert(repositories).values(
            id=repository.id,
            workspace_id=repository.workspace_id,
            full_name=repository.full_name.value,
            default_branch=repository.default_branch.value,
            connected_by=repository.connected_by,
            connected_at=repository.connected_at,
        )
        try:
            # A SAVEPOINT, so a duplicate leaves the caller's transaction usable.
            async with self._conn.begin_nested():
                await self._conn.execute(statement)
        except IntegrityError as exc:
            if UNIQUE_FULL_NAME_INDEX in str(exc.orig):
                raise RepositoryAlreadyConnected(
                    f"{repository.full_name} is already connected to this workspace."
                ) from exc
            raise

    async def list_connected_by(self, user_id: uuid.UUID) -> list[Repository]:
        result = await self._conn.execute(
            select(repositories)
            .where(repositories.c.connected_by == user_id)
            .order_by(repositories.c.connected_at, repositories.c.id)
        )
        return [_to_domain(row) for row in result.mappings()]


def _to_domain(row: RowMapping) -> Repository:
    return Repository(
        id=row["id"],
        workspace_id=row["workspace_id"],
        full_name=RepositoryFullName(row["full_name"]),
        default_branch=RepositoryDefaultBranch(row["default_branch"]),
        connected_by=row["connected_by"],
        connected_at=row["connected_at"],
    )
