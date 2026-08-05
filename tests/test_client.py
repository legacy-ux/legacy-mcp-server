import httpx
import pytest

from legacy_mcp_server.client import LegacyHubClient
from legacy_mcp_server.config import Settings
from legacy_mcp_server.errors import LegacyHubError


def settings() -> Settings:
    return Settings(
        legacy_hub_base_url="https://hub.example.test",
        legacy_hub_token="test-token",
    )


@pytest.mark.asyncio
async def test_client_sends_bearer_token_and_returns_json() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer test-token"
        return httpx.Response(200, json={"status": "healthy"})

    client = LegacyHubClient(settings(), transport=httpx.MockTransport(handler))
    try:
        assert await client.request("GET", "/health") == {"status": "healthy"}
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_client_preserves_safe_hub_error_detail() -> None:
    transport = httpx.MockTransport(
        lambda request: httpx.Response(409, json={"detail": "Task is already complete."})
    )
    client = LegacyHubClient(settings(), transport=transport)
    try:
        with pytest.raises(LegacyHubError, match="Task is already complete") as exc_info:
            await client.request("POST", "/api/v1/tasks/example/actions/transition")
        assert exc_info.value.status_code == 409
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_client_translates_unstructured_auth_error() -> None:
    transport = httpx.MockTransport(lambda request: httpx.Response(401, text="denied"))
    client = LegacyHubClient(settings(), transport=transport)
    try:
        with pytest.raises(LegacyHubError, match="authentication token"):
            await client.request("GET", "/api/v1/auth/me")
    finally:
        await client.close()

