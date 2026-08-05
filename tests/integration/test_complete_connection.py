import asyncio
import os
import time

import httpx
import pytest
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from sqlalchemy import create_engine, text


MCP_URL = "http://127.0.0.1:8001/mcp"


async def _wait_for_services() -> None:
    deadline = time.monotonic() + 30
    async with httpx.AsyncClient() as client:
        while time.monotonic() < deadline:
            try:
                hub = await client.get("http://127.0.0.1:8000/health")
                mcp = await client.get(MCP_URL)
                if hub.status_code == 200 and mcp.status_code in {200, 400, 405, 406}:
                    return
            except httpx.RequestError:
                pass
            await asyncio.sleep(0.5)
    pytest.fail("Legacy Hub and MCP server did not become ready within 30 seconds.")


def _structured(result):
    assert not result.isError
    assert result.structuredContent is not None
    return result.structuredContent["result"]


@pytest.mark.asyncio
async def test_complete_mcp_hub_postgres_connection() -> None:
    await _wait_for_services()

    async with streamable_http_client(MCP_URL) as (read_stream, write_stream, _):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            health = _structured(await session.call_tool("legacy_health", {}))
            assert health == {"status": "healthy", "service": "legacy-hub"}

            identity = _structured(await session.call_tool("who_am_i", {}))
            assert identity["subject"] == "legacy-mcp-integration"
            assert identity["director_key"] == "owner"
            assert identity["is_human"] is False

            directors = _structured(await session.call_tool("list_directors", {}))
            if not directors:
                pytest.fail("The Director Registry must be synchronized before MCP use.")
            owner = next(item for item in directors if item["key"] == "owner")

            created = _structured(
                await session.call_tool(
                    "create_task",
                    {
                        "director_id": owner["id"],
                        "title": "Complete MCP connection test",
                        "description": "Created through MCP and stored by Legacy Hub.",
                        "priority": "high",
                    },
                )
            )
            task_id = created["id"]

            message = _structured(
                await session.call_tool(
                    "add_task_message",
                    {
                        "task_id": task_id,
                        "director_id": owner["id"],
                        "content": "MCP reached Legacy Hub and PostgreSQL.",
                    },
                )
            )
            assert message["task_id"] == task_id

            approval = _structured(
                await session.call_tool(
                    "request_approval",
                    {
                        "task_id": task_id,
                        "director_id": owner["id"],
                        "action": "customer_first_send",
                        "request_details": "Verify that MCP can request but not decide approval.",
                    },
                )
            )
            assert approval["status"] == "pending"

            audits = _structured(
                await session.call_tool("read_audit_history", {"task_id": task_id})
            )
            assert {item["event_type"] for item in audits} >= {
                "message.created",
                "approval.requested",
            }

    engine = create_engine(os.environ["DATABASE_URL"])
    with engine.connect() as connection:
        assert connection.execute(
            text("select count(*) from tasks where id = cast(:id as uuid)"), {"id": task_id}
        ).scalar_one() == 1
        assert connection.execute(
            text("select count(*) from messages where task_id = cast(:id as uuid)"),
            {"id": task_id},
        ).scalar_one() == 1
        assert connection.execute(
            text("select count(*) from approvals where task_id = cast(:id as uuid)"),
            {"id": task_id},
        ).scalar_one() == 1
    engine.dispose()
