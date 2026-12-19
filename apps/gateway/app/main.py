"""FastAPI application entry point for the Ontaix gateway."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.routing import Route

from app.clients.model_catalogue import ModelCatalogue
from app.clients.secret_store import SecretStore
from app.config import Settings, get_settings
from app.models.agents.ontaix_agent import OntaixAgent
from app.models.agents.outside_agent import OutsideAgent
from app.models.auth.registered_client import RegisteredClient
from app.routers import agent_cards, authorization_server, health, protected_resource
from app.services.a2a_door import A2A_BASE_PATH, build_a2a_app
from app.services.authorization_service import CodeApproval
from app.services.bearer_guard import guard
from app.services.gateway_components import build_components
from app.services.mcp_door import build_mcp_session_manager
from app.utilities.access_log import install_access_log_filter

logger = logging.getLogger(__name__)

MCP_PATH = "/mcp"


def create_app(
    settings: Settings | None = None,
    *,
    clients: list[RegisteredClient] | None = None,
    catalogue: ModelCatalogue | None = None,
    agents: list[OntaixAgent] | None = None,
    outside_agents: list[OutsideAgent] | None = None,
    secrets: SecretStore | None = None,
    approve_code: CodeApproval | None = None,
) -> FastAPI:
    """Build the FastAPI application and mount every door.

    `clients` are the pre-registered clients of the authorization server, `catalogue` the read
    port onto the Live releases, `agents` the agents of Ontaix that accept tasks, and
    `outside_agents` the approved cards of agents built elsewhere. Without them no caller is
    registered, every read tool answers `unavailable`, and no A2A address is served.
    Without a server-side `approve_code` decision, only client credentials are available.
    """
    settings = settings or get_settings()
    logging.basicConfig(level=settings.log_level)
    install_access_log_filter()
    components = build_components(
        settings,
        clients=clients,
        catalogue=catalogue,
        agents=agents,
        outside_agents=outside_agents,
        secrets=secrets,
        approve_code=approve_code,
    )
    mcp_sessions = build_mcp_session_manager(components.tools, components.clients)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        worker = asyncio.create_task(components.runs.work())
        try:
            async with mcp_sessions.run():
                yield
        finally:
            worker.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await worker

    application = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
    application.state.components = components
    application.include_router(health.router)
    application.include_router(protected_resource.router)
    application.include_router(authorization_server.router)
    application.include_router(agent_cards.router)
    mcp_endpoint = guard(mcp_sessions.handle_request, components.tokens, settings.public_url)
    application.router.routes.append(
        Route(MCP_PATH, endpoint=mcp_endpoint, methods=["GET", "POST", "DELETE"])
    )
    for agent in components.agents.values():
        a2a_app = build_a2a_app(
            agent,
            clients=components.clients,
            runs=components.runs,
            chains=components.chains,
            public_url=settings.public_url,
            issuer=components.tokens.issuer,
            supports_authorization_code=components.authorization.supports_authorization_code,
        )
        application.router.routes.append(
            Route(
                f"{A2A_BASE_PATH}/{agent.agent_id}",
                endpoint=guard(a2a_app, components.tokens, settings.public_url),
                methods=["POST"],
            )
        )
    return application


app = create_app()
