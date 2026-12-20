"""HTTP routes of the sources context."""

from fastapi import APIRouter

from app.shared.events import bus
from app.shared.http import Connection, CurrentUserId
from app.sources.app.service import ConnectRepository, ListConnectedRepositories
from app.sources.infra.http.dto import ConnectRepositoryRequest, RepositoryResponse
from app.sources.infra.postgres.repository_repo import PostgresRepositoryRepository

router = APIRouter(tags=["sources"])


@router.post("/repositories", status_code=201)
async def connect_repository(
    body: ConnectRepositoryRequest, user_id: CurrentUserId, conn: Connection
) -> RepositoryResponse:
    connect = ConnectRepository(PostgresRepositoryRepository(conn), bus.publish)
    repository = await connect(body.workspace_id, body.full_name, body.default_branch, user_id)
    return RepositoryResponse.from_domain(repository)


@router.get("/repositories")
async def list_connected_repositories(
    user_id: CurrentUserId, conn: Connection
) -> list[RepositoryResponse]:
    list_ = ListConnectedRepositories(PostgresRepositoryRepository(conn))
    return [RepositoryResponse.from_domain(r) for r in await list_(user_id)]
