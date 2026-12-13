import httpx

from app.main import build_modules


async def test_app_boots_and_health_is_ok(client: httpx.AsyncClient) -> None:
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_all_four_contexts_are_registered() -> None:
    names = [m.name for m in build_modules()]

    assert names == ["identity", "sources", "indexing", "knowledge"]
