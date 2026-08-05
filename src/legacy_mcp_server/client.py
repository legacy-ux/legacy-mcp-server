from typing import Any

import httpx

from legacy_mcp_server.config import Settings
from legacy_mcp_server.errors import LegacyHubError


class LegacyHubClient:
    def __init__(self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._client = httpx.AsyncClient(
            base_url=str(settings.legacy_hub_base_url).rstrip("/"),
            headers={
                "Authorization": f"Bearer {settings.legacy_hub_token}",
                "Accept": "application/json",
                "User-Agent": "legacy-mcp-server/0.1.0",
            },
            timeout=settings.legacy_mcp_request_timeout_seconds,
            transport=transport,
        )

    async def close(self) -> None:
        await self._client.aclose()

    async def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> Any:
        try:
            response = await self._client.request(method, path, params=params, json=json)
        except httpx.TimeoutException as exc:
            raise LegacyHubError("Legacy Hub did not respond before the request timed out.") from exc
        except httpx.RequestError as exc:
            raise LegacyHubError("Legacy Hub is currently unreachable.") from exc

        if response.is_error:
            detail = self._error_detail(response)
            raise LegacyHubError(detail, status_code=response.status_code)

        if response.status_code == 204:
            return None
        return response.json()

    @staticmethod
    def _error_detail(response: httpx.Response) -> str:
        try:
            body = response.json()
        except ValueError:
            body = None
        if isinstance(body, dict):
            detail = body.get("detail")
            if isinstance(detail, str):
                return detail
        messages = {
            401: "Legacy Hub rejected the configured authentication token.",
            403: "The authenticated Director does not have permission for this action.",
            404: "The requested Legacy record was not found.",
            409: "Legacy Hub rejected the action because it conflicts with workflow rules.",
        }
        return messages.get(response.status_code, f"Legacy Hub returned HTTP {response.status_code}.")

