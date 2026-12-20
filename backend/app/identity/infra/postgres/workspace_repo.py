"""Postgres adapter for the WorkspaceRepository port.

Works on a connection the caller owns, so the caller decides the transaction boundary.
"""

import uuid

from sqlalchemy import Column, DateTime, MetaData, String, Table, insert, select
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.engine import RowMapping
from sqlalchemy.ext.asyncio import AsyncConnection

from app.identity.domain.workspace import Workspace, WorkspaceName

metadata = MetaData()

# Mirrors migration 0002. The schema itself is owned by Alembic, not by this definition.
workspaces = Table(
    "workspaces",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("name", String(80), nullable=False),
    Column("owner_id", UUID(as_uuid=True), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)


class PostgresWorkspaceRepository:
    def __init__(self, conn: AsyncConnection) -> None:
        self._conn = conn

    async def add(self, workspace: Workspace) -> None:
        await self._conn.execute(
            insert(workspaces).values(
                id=workspace.id,
                name=workspace.name.value,
                owner_id=workspace.owner_id,
                created_at=workspace.created_at,
            )
        )

    async def list_by_owner(self, owner_id: uuid.UUID) -> list[Workspace]:
        result = await self._conn.execute(
            select(workspaces)
            .where(workspaces.c.owner_id == owner_id)
            .order_by(workspaces.c.created_at, workspaces.c.id)
        )
        return [_to_domain(row) for row in result.mappings()]


def _to_domain(row: RowMapping) -> Workspace:
    return Workspace(
        id=row["id"],
        name=WorkspaceName(row["name"]),
        owner_id=row["owner_id"],
        created_at=row["created_at"],
    )
