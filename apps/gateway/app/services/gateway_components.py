"""Everything one gateway process holds, built once when the application starts."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from app.clients.model_catalogue import ModelCatalogue, NoModelCatalogue
from app.clients.secret_store import ProcessSecretStore, SecretStore
from app.config import Settings
from app.models.agents.ontaix_agent import OntaixAgent
from app.models.agents.outside_agent import OutsideAgent
from app.models.auth.registered_client import RegisteredClient
from app.repositories.authorization_code_repository import AuthorizationCodeRepository
from app.repositories.client_repository import ClientRepository
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.task_chain_repository import TaskChainRepository
from app.repositories.unregistered_caller_repository import UnregisteredCallerRepository
from app.services.authorization_service import AuthorizationService, CodeApproval
from app.services.ontaix_agent_runner import OntaixAgentRunner
from app.services.outbound_task_service import OutboundTaskService
from app.services.run_queue import RunQueue
from app.services.signing_key import SigningKey
from app.services.token_service import TokenService
from app.services.tool_service import ToolService

logger = logging.getLogger(__name__)

AUTHORIZATION_SERVER_PATH = "/oauth"


@dataclass
class GatewayComponents:
    """The stores and services of one gateway process."""

    settings: Settings
    clients: ClientRepository
    unregistered_callers: UnregisteredCallerRepository
    signing_key: SigningKey
    tokens: TokenService
    authorization: AuthorizationService
    tools: ToolService
    agents: dict[str, OntaixAgent]
    runs: RunQueue
    chains: TaskChainRepository
    outbound: OutboundTaskService


def build_components(
    settings: Settings,
    *,
    clients: list[RegisteredClient] | None = None,
    catalogue: ModelCatalogue | None = None,
    agents: list[OntaixAgent] | None = None,
    outside_agents: list[OutsideAgent] | None = None,
    secrets: SecretStore | None = None,
    approve_code: CodeApproval | None = None,
) -> GatewayComponents:
    """Build the components.

    With no catalogue, every read tool answers `unavailable`. With no agents, no A2A address is
    served. With no outside agents, no task leaves the gateway.
    """
    public_url = settings.public_url.rstrip("/")
    client_repository = ClientRepository(clients)
    unregistered_callers = UnregisteredCallerRepository()
    signing_key = SigningKey()
    refresh_tokens = RefreshTokenRepository(access_ttl_seconds=settings.access_token_ttl_seconds)
    tokens = TokenService(
        signing_key=signing_key,
        clients=client_repository,
        refresh_tokens=refresh_tokens,
        issuer=f"{public_url}{AUTHORIZATION_SERVER_PATH}",
        gateway_resource=public_url,
        ttl_seconds=settings.access_token_ttl_seconds,
    )
    authorization = AuthorizationService(
        clients=client_repository,
        codes=AuthorizationCodeRepository(),
        refresh_tokens=refresh_tokens,
        unregistered_callers=unregistered_callers,
        tokens=tokens,
        code_ttl_seconds=settings.authorization_code_ttl_seconds,
        refresh_ttl_seconds=settings.refresh_token_ttl_seconds,
        approve_code=approve_code,
    )
    tools = ToolService(catalogue or NoModelCatalogue())
    runs = RunQueue(OntaixAgentRunner(tools))
    native = {agent.agent_id: agent for agent in agents or []}
    chains = TaskChainRepository(clients or [], agents or [], outside_agents or [], public_url)
    return GatewayComponents(
        settings=settings,
        clients=client_repository,
        unregistered_callers=unregistered_callers,
        signing_key=signing_key,
        tokens=tokens,
        authorization=authorization,
        tools=tools,
        agents=native,
        runs=runs,
        chains=chains,
        outbound=OutboundTaskService(
            outside_agents or [],
            secrets or ProcessSecretStore(),
            chains=chains,
            runs=runs,
            agents=native,
        ),
    )
