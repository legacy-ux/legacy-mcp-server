# Legacy MCP Server

The controlled MCP doorway between ChatGPT and Legacy Hub.

```text
ChatGPT -> Legacy MCP Server -> Legacy Hub -> PostgreSQL
```

The server does not access PostgreSQL directly. Legacy Hub remains the source of truth for
authentication, Director permissions, approval rules, workflow validation, and audit history.

## Initial tools

- `legacy_health`
- `who_am_i`
- `list_directors`
- `get_director`
- `list_tasks`
- `get_task`
- `create_task`
- `assign_task`
- `transition_task`
- `add_task_message`
- `list_task_messages`
- `request_approval`
- `get_approval`
- `list_approvals`
- `read_audit_history`

Approval decisions are deliberately excluded. Human reviewers make consequential decisions through
Legacy Hub, which enforces the Director approval matrix and records reviewer identity.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
legacy-mcp-server
```

The default transport is `stdio`. Set `LEGACY_MCP_TRANSPORT=streamable-http` to expose MCP over HTTP.
Secrets belong in environment variables and must never be committed.

## Validate

```bash
ruff check .
pytest
```

