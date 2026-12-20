import uuid
from collections.abc import Callable
from datetime import datetime

import httpx
import pytest

from app.shared.db import get_connection
from app.shared.events import Event, RepositoryConnected, bus

pytestmark = pytest.mark.integration


@pytest.fixture
def api(make_api_client: Callable[..., httpx.AsyncClient]) -> httpx.AsyncClient:
    return make_api_client(get_connection)


def as_user(user_id: uuid.UUID) -> dict[str, str]:
    return {"X-User-Id": str(user_id)}


def body(workspace_id: uuid.UUID, full_name: str = "octocat/hello", branch: str = "main") -> dict:  # type: ignore[type-arg]
    return {"workspace_id": str(workspace_id), "full_name": full_name, "default_branch": branch}


async def test_connect_returns_201_with_body(api: httpx.AsyncClient) -> None:
    user_id, workspace_id = uuid.uuid4(), uuid.uuid4()

    response = await api.post(
        "/repositories",
        json=body(workspace_id, " octocat/Hello ", " main "),
        headers=as_user(user_id),
    )

    assert response.status_code == 201
    data = response.json()
    assert data["full_name"] == "octocat/Hello"
    assert data["default_branch"] == "main"
    assert data["workspace_id"] == str(workspace_id)
    assert data["connected_by"] == str(user_id)
    uuid.UUID(data["id"])
    assert data["connected_at"]


async def test_list_returns_only_the_callers_repositories_in_order(
    api: httpx.AsyncClient,
) -> None:
    alice, bob, workspace_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    first = await api.post(
        "/repositories", json=body(workspace_id, "o/one"), headers=as_user(alice)
    )
    second = await api.post(
        "/repositories", json=body(workspace_id, "o/two"), headers=as_user(alice)
    )
    await api.post("/repositories", json=body(workspace_id, "o/three"), headers=as_user(bob))

    response = await api.get("/repositories", headers=as_user(alice))

    assert response.status_code == 200
    assert [r["id"] for r in response.json()] == [first.json()["id"], second.json()["id"]]


async def test_list_is_empty_for_user_without_repositories(api: httpx.AsyncClient) -> None:
    response = await api.get("/repositories", headers=as_user(uuid.uuid4()))

    assert response.status_code == 200
    assert response.json() == []


async def test_connecting_the_same_repo_twice_returns_409(api: httpx.AsyncClient) -> None:
    user_id, workspace_id = uuid.uuid4(), uuid.uuid4()
    await api.post(
        "/repositories", json=body(workspace_id, "octocat/hello"), headers=as_user(user_id)
    )

    response = await api.post(
        "/repositories", json=body(workspace_id, "OctoCat/Hello"), headers=as_user(user_id)
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "repository_already_connected"
    assert len((await api.get("/repositories", headers=as_user(user_id))).json()) == 1


@pytest.mark.parametrize(
    ("full_name", "branch", "code"),
    [
        ("not-a-repo", "main", "invalid_repository_full_name"),
        ("octocat/" + "r" * 101, "main", "invalid_repository_full_name"),
        ("octocat/hello", "", "invalid_default_branch"),
        ("octocat/hello", "two words", "invalid_default_branch"),
    ],
)
async def test_invalid_values_return_422_with_domain_code(
    api: httpx.AsyncClient, full_name: str, branch: str, code: str
) -> None:
    user_id = uuid.uuid4()

    response = await api.post(
        "/repositories", json=body(uuid.uuid4(), full_name, branch), headers=as_user(user_id)
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == code
    assert (await api.get("/repositories", headers=as_user(user_id))).json() == []


@pytest.mark.parametrize(
    "payload",
    [
        {"full_name": "octocat/hello", "default_branch": "main"},
        {"workspace_id": "not-a-uuid", "full_name": "octocat/hello", "default_branch": "main"},
    ],
)
async def test_malformed_body_returns_422_in_the_error_shape(
    api: httpx.AsyncClient,
    payload: dict,  # type: ignore[type-arg]
) -> None:
    response = await api.post("/repositories", json=payload, headers=as_user(uuid.uuid4()))

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "invalid_request"
    assert "workspace_id" in error["message"]


@pytest.mark.parametrize("headers", [{}, {"X-User-Id": "not-a-uuid"}])
async def test_missing_or_bad_user_header_returns_401(
    api: httpx.AsyncClient, headers: dict[str, str]
) -> None:
    post = await api.post("/repositories", json=body(uuid.uuid4()), headers=headers)
    get = await api.get("/repositories", headers=headers)

    for response in (post, get):
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "unauthorized"


async def test_connect_publishes_repository_connected_once(api: httpx.AsyncClient) -> None:
    received: list[Event] = []

    async def record(event: Event) -> None:
        received.append(event)

    bus.subscribe(RepositoryConnected, record)
    user_id, workspace_id = uuid.uuid4(), uuid.uuid4()

    created = await api.post("/repositories", json=body(workspace_id), headers=as_user(user_id))
    duplicate = await api.post("/repositories", json=body(workspace_id), headers=as_user(user_id))

    assert duplicate.status_code == 409
    data = created.json()
    assert received == [
        RepositoryConnected(
            repository_id=uuid.UUID(data["id"]),
            workspace_id=workspace_id,
            full_name="octocat/hello",
            default_branch="main",
            connected_at=datetime.fromisoformat(data["connected_at"]),
        )
    ]
