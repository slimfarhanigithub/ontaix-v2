"""The cards of the agents of Ontaix, at the current and at the earlier well-known path."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from app.services.a2a_door import A2A_BASE_PATH, CARD_PATH, EARLIER_CARD_PATH, card_of
from app.services.gateway_components import GatewayComponents

logger = logging.getLogger(__name__)

router = APIRouter(tags=["agent cards"])


@router.get(f"{A2A_BASE_PATH}/{{agent_id}}{CARD_PATH}")
@router.get(f"{A2A_BASE_PATH}/{{agent_id}}{EARLIER_CARD_PATH}")
async def agent_card(agent_id: str, request: Request) -> dict[str, Any]:
    """The card of one agent. The skills are given only with a valid gateway token.

    There is no list of agents: an address that holds no agent answers 404.
    """
    components: GatewayComponents = request.app.state.components
    agent = components.agents.get(agent_id)
    if agent is None:
        raise HTTPException(status_code=404)
    with_skills = await _has_valid_token(request, components)
    return card_of(
        agent,
        public_url=components.settings.public_url,
        issuer=components.tokens.issuer,
        with_skills=with_skills,
        supports_authorization_code=components.authorization.supports_authorization_code,
    )


async def _has_valid_token(request: Request, components: GatewayComponents) -> bool:
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        return False
    return await components.tokens.verify_token(header[7:]) is not None
