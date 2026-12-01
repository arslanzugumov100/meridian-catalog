from httpx import ASGITransport, AsyncClient

from meridian_catalog.main import app


async def test_healthz() -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "catalog"}
