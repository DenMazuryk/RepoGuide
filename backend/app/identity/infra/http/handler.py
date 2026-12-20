"""HTTP routes of the identity context."""

import uuid
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncConnection

from app.identity.app.service import CreateWorkspace, ListWorkspaces
from app.identity.infra.http.dto import CreateWorkspaceRequest, WorkspaceResponse
from app.identity.infra.postgres.workspace_repo import PostgresWorkspaceRepository
from app.shared.db import get_engine
from app.shared.errors import UnauthorizedError

router = APIRouter(tags=["identity"])


async def get_connection() -> AsyncIterator[AsyncConnection]:
    """One transaction per request: committed on success, rolled back on error."""
    async with get_engine().begin() as conn:
        yield conn


async def get_current_user_id(
    x_user_id: Annotated[str | None, Header()] = None,
) -> uuid.UUID:
    """Stub until GitHub sign-in lands: the caller's user id comes from the X-User-Id header."""
    if x_user_id is None:
        raise UnauthorizedError("Missing X-User-Id header.")
    try:
        return uuid.UUID(x_user_id)
    except ValueError as exc:
        raise UnauthorizedError("X-User-Id must be a UUID.") from exc


Connection = Annotated[AsyncConnection, Depends(get_connection)]
CurrentUserId = Annotated[uuid.UUID, Depends(get_current_user_id)]


@router.post("/workspaces", status_code=201)
async def create_workspace(
    body: CreateWorkspaceRequest, user_id: CurrentUserId, conn: Connection
) -> WorkspaceResponse:
    create = CreateWorkspace(PostgresWorkspaceRepository(conn))
    return WorkspaceResponse.from_domain(await create(body.name, user_id))


@router.get("/workspaces")
async def list_workspaces(user_id: CurrentUserId, conn: Connection) -> list[WorkspaceResponse]:
    list_ = ListWorkspaces(PostgresWorkspaceRepository(conn))
    return [WorkspaceResponse.from_domain(w) for w in await list_(user_id)]
