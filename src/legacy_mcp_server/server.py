from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

from legacy_mcp_server.client import LegacyHubClient
from legacy_mcp_server.config import get_settings

mcp = FastMCP(
    "Legacy",
    instructions="Controlled access to Legacy Hub workflows and records.",
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=[
            "127.0.0.1:*",
            "localhost:*",
            "mcp.alllandscapetampa.net",
            "mcp.alllandscapetampa.net:*",
        ],
        allowed_origins=[
            "http://127.0.0.1:*",
            "http://localhost:*",
            "https://mcp.alllandscapetampa.net",
        ],
    ),
)


def _client() -> LegacyHubClient:
    return LegacyHubClient(get_settings())


async def _call(method: str, path: str, **kwargs: Any) -> Any:
    client = _client()
    try:
        return await client.request(method, path, **kwargs)
    finally:
        await client.close()


def _without_none(values: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in values.items() if value is not None}


@mcp.tool()
async def legacy_health() -> dict[str, Any]:
    """Check whether Legacy Hub is alive. This endpoint does not modify data."""
    return await _call("GET", "/health")


@mcp.tool()
async def who_am_i() -> dict[str, Any]:
    """Return the authenticated Legacy identity and its effective permissions."""
    return await _call("GET", "/api/v1/auth/me")


@mcp.tool()
async def list_directors(active_only: bool = True) -> list[dict[str, Any]]:
    """List Legacy's registered Director seats."""
    return await _call("GET", "/api/v1/directors", params={"active_only": active_only})


@mcp.tool()
async def get_director(key: str) -> dict[str, Any]:
    """Get one Director by its stable key."""
    return await _call("GET", f"/api/v1/directors/{key}")


@mcp.tool()
async def list_tasks(
    director_id: str | None = None,
    specialist_id: str | None = None,
    status: str | None = None,
    priority: str | None = None,
) -> list[dict[str, Any]]:
    """List tasks, optionally filtered by owner, assignee, status, or priority."""
    params = _without_none(
        {"director_id": director_id, "specialist_id": specialist_id, "status": status, "priority": priority}
    )
    return await _call("GET", "/api/v1/tasks", params=params)


@mcp.tool()
async def get_task(task_id: str) -> dict[str, Any]:
    """Get one Legacy task by UUID."""
    return await _call("GET", f"/api/v1/tasks/{task_id}")


@mcp.tool()
async def create_task(
    director_id: str,
    title: str,
    description: str | None = None,
    specialist_id: str | None = None,
    priority: str = "normal",
    due_at: str | None = None,
) -> dict[str, Any]:
    """Create a Director-owned task; Specialist assignment is optional."""
    payload = _without_none(
        {
            "director_id": director_id,
            "specialist_id": specialist_id,
            "title": title,
            "description": description,
            "priority": priority,
            "due_at": due_at,
        }
    )
    return await _call("POST", "/api/v1/tasks", json=payload)


@mcp.tool()
async def assign_task(task_id: str, specialist_id: str | None = None) -> dict[str, Any]:
    """Assign a task to a Specialist, or pass null to remove the assignment."""
    return await _call(
        "POST", f"/api/v1/tasks/{task_id}/actions/assign", json={"specialist_id": specialist_id}
    )


@mcp.tool()
async def transition_task(task_id: str, status: str) -> dict[str, Any]:
    """Move a task through a transition allowed by Legacy Hub workflow rules."""
    return await _call(
        "POST", f"/api/v1/tasks/{task_id}/actions/transition", json={"status": status}
    )


@mcp.tool()
async def add_task_message(
    task_id: str,
    director_id: str,
    content: str,
    direction: str = "internal",
    specialist_id: str | None = None,
    channel: str | None = "mcp",
    external_id: str | None = None,
) -> dict[str, Any]:
    """Add a task-bound message after Legacy Hub validates ownership and permissions."""
    payload = _without_none(
        {
            "director_id": director_id,
            "specialist_id": specialist_id,
            "direction": direction,
            "content": content,
            "channel": channel,
            "external_id": external_id,
        }
    )
    return await _call("POST", f"/api/v1/messages/tasks/{task_id}", json=payload)


@mcp.tool()
async def list_task_messages(task_id: str) -> list[dict[str, Any]]:
    """List messages belonging to a Legacy task."""
    return await _call("GET", "/api/v1/messages", params={"task_id": task_id})


@mcp.tool()
async def request_approval(
    task_id: str,
    director_id: str,
    action: str,
    request_details: str | None = None,
) -> dict[str, Any]:
    """Request human review for a consequential task action; this does not decide it."""
    payload = _without_none(
        {"director_id": director_id, "action": action, "request_details": request_details}
    )
    return await _call("POST", f"/api/v1/approvals/tasks/{task_id}", json=payload)


@mcp.tool()
async def get_approval(approval_id: str) -> dict[str, Any]:
    """Get one approval request and its current human decision status."""
    return await _call("GET", f"/api/v1/approvals/{approval_id}")


@mcp.tool()
async def list_approvals(
    task_id: str | None = None,
    director_id: str | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    """List approval requests with optional task, Director, and status filters."""
    return await _call(
        "GET",
        "/api/v1/approvals",
        params=_without_none({"task_id": task_id, "director_id": director_id, "status": status}),
    )


@mcp.tool()
async def read_audit_history(
    director_id: str | None = None,
    task_id: str | None = None,
    event_type: str | None = None,
    entity_type: str | None = None,
    entity_id: str | None = None,
) -> list[dict[str, Any]]:
    """Read append-only Legacy audit history. This tool cannot alter audit records."""
    params = _without_none(
        {
            "director_id": director_id,
            "task_id": task_id,
            "event_type": event_type,
            "entity_type": entity_type,
            "entity_id": entity_id,
        }
    )
    return await _call("GET", "/api/v1/audits", params=params)


def main() -> None:
    settings = get_settings()
    if settings.legacy_mcp_transport == "streamable-http":
        mcp.settings.host = settings.legacy_mcp_http_host
        mcp.settings.port = settings.legacy_mcp_http_port
    mcp.run(transport=settings.legacy_mcp_transport)


if __name__ == "__main__":
    main()
