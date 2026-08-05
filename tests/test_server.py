import pytest

from legacy_mcp_server import server


@pytest.mark.asyncio
async def test_create_task_uses_hub_contract(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    async def fake_call(method: str, path: str, **kwargs):
        captured.update(method=method, path=path, **kwargs)
        return {"id": "task-id"}

    monkeypatch.setattr(server, "_call", fake_call)
    result = await server.create_task(
        director_id="director-id", title="Prepare proposal", description=None
    )

    assert result == {"id": "task-id"}
    assert captured == {
        "method": "POST",
        "path": "/api/v1/tasks",
        "json": {
            "director_id": "director-id",
            "title": "Prepare proposal",
            "priority": "normal",
        },
    }


@pytest.mark.asyncio
async def test_request_approval_cannot_decide_approval(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    async def fake_call(method: str, path: str, **kwargs):
        captured.update(method=method, path=path, **kwargs)
        return {"status": "pending"}

    monkeypatch.setattr(server, "_call", fake_call)
    result = await server.request_approval(
        task_id="task-id",
        director_id="director-id",
        action="customer_first_send",
        request_details="Review before sending",
    )

    assert result == {"status": "pending"}
    assert captured["path"] == "/api/v1/approvals/tasks/task-id"
    assert "status" not in captured["json"]

