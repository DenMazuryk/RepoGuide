"""HTTP routes of the identity context."""

from fastapi import APIRouter

from app.identity.app.service import CreateWorkspace, ListWorkspaces
from app.identity.infra.http.dto import CreateWorkspaceRequest, WorkspaceResponse
from app.identity.infra.postgres.workspace_repo import PostgresWorkspaceRepository
from app.shared.http import Connection, CurrentUserId

router = APIRouter(tags=["identity"])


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
