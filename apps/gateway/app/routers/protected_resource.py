"""Protected Resource Metadata of the gateway (RFC 9728)."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Request

from app.services.bearer_guard import PROTECTED_RESOURCE_METADATA_PATH
from app.services.gateway_components import GatewayComponents

logger = logging.getLogger(__name__)

router = APIRouter(tags=["protected resource"])


@router.get(PROTECTED_RESOURCE_METADATA_PATH)
@router.get(f"{PROTECTED_RESOURCE_METADATA_PATH}/mcp")
def protected_resource_metadata(request: Request) -> dict[str, Any]:
    """The resource identifier of the gateway and the authorization server that issues for it.

    Served at the root and at the path of the MCP door, the two addresses an MCP client tries.
    """
    components: GatewayComponents = request.app.state.components
    return {
        "resource": components.tokens.gateway_resource,
        "authorization_servers": [components.tokens.issuer],
        "bearer_methods_supported": ["header"],
        "resource_name": "Ontaix gateway",
    }
