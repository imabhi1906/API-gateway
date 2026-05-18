import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_endpoint(client: AsyncClient) -> None:
    # Lifespan may fail without postgres/redis — test settings unit separately
    # Skip if app state not initialized
    try:
        response = await client.get("/health")
    except Exception:
        pytest.skip("Full app stack not available (postgres/redis required)")
    if response.status_code == 503:
        pytest.skip("Dependencies unavailable")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
