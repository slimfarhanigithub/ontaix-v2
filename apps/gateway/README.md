# Ontaix Gateway

Python 3.12 FastAPI service managed by uv. It is the one door for agents and applications: MCP for agents, A2A for tasks between agents, and an OAuth 2.1 resource server in front of both. This early build is the build of trial T-004 (`docs/trials/T-004-outside-agents.md`); it is not deployed.

## Layout

```text
app/
  main.py                 create_app(): mounts the doors; the run worker runs in its lifespan
  config.py               single pydantic-settings Settings class, env prefix ONTAIX_
  clients/                model_catalogue.py (read port onto the Live releases), secret_store.py
  models/                 auth/, catalogue/, agents/: one shape per file
  repositories/           registered clients, authorization codes, refresh tokens, refused callers
  routers/
    health.py             GET /healthz
    protected_resource.py GET /.well-known/oauth-protected-resource (RFC 9728)
    authorization_server.py  metadata (RFC 8414), /oauth/authorize, /oauth/token, /oauth/jwks
    agent_cards.py        GET /a2a/v1/agents/{agentId}/.well-known/agent-card.json and agent.json
  services/
    signing_key.py, token_service.py, authorization_service.py, bearer_guard.py
    tool_service.py       the read tools of contracts/mcp-tools.yaml, checked against the contract
    mcp_door.py           POST /mcp: streamable HTTP, no protocol session (2026-07-28, 2025-11-25)
    a2a_door.py           POST /a2a/v1/agents/{agentId}: A2A 1.0 JSON-RPC and the 0.3 wire format
    run_queue.py, ontaix_agent_runner.py   one task is one run, taken by the worker
    outbound_task_service.py               tasks to agents built elsewhere, approved cards only
  utilities/              resource_url.py, card_digest.py
tests/
  test_health.py
  t004/                   trial T-004: live gateway, outside agents, in-process trial catalogue
```

Without registered clients, a catalogue and agents, `create_app()` serves a gateway that refuses every caller, answers `unavailable` to every read tool and serves no A2A address.

## Conventions

Same as `apps/api`: absolute imports from `app.`, built-in generics, empty `__init__.py` files, module file order docstring, imports, logger, constants, public symbols, private helpers.

## Run Locally

```bash
uv sync
uv run uvicorn app.main:app --reload --port 8100
uv run pytest
uv run ruff check
```
