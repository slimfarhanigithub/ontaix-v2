"""The second client path of trial T-004: authorization code with PKCE, browser-less.

It uses the OAuth client of the official MCP Python SDK with a client registered by hand, as a
platform such as Microsoft Copilot Studio does. The browser step is scripted: the redirect
handler requests the authorization address without following the redirect, and the callback
handler hands the code, the state and the issuer from the redirect back to the SDK. The trial's
authorization endpoint asks no person to sign in (see the trial report).
"""

from __future__ import annotations

from urllib.parse import parse_qs, urlsplit

import httpx2
from mcp.client.auth import OAuthClientProvider
from mcp.shared.auth import (
    AuthorizationCodeResult,
    OAuthClientInformationFull,
    OAuthClientMetadata,
    OAuthToken,
)
from pydantic import AnyUrl


class MemoryTokenStorage:
    """Holds the pre-registered client and the tokens in memory, for one test."""

    def __init__(self, client_info: OAuthClientInformationFull) -> None:
        self.client_info = client_info
        self.tokens: OAuthToken | None = None

    async def get_tokens(self) -> OAuthToken | None:
        return self.tokens

    async def set_tokens(self, tokens: OAuthToken) -> None:
        self.tokens = tokens

    async def get_client_info(self) -> OAuthClientInformationFull | None:
        return self.client_info

    async def set_client_info(self, client_info: OAuthClientInformationFull) -> None:
        self.client_info = client_info


class ScriptedBrowser:
    """Plays the browser: opens the authorization address and reads the redirect."""

    def __init__(self) -> None:
        self.authorization_urls: list[str] = []
        self._result: AuthorizationCodeResult | None = None

    async def open(self, authorization_url: str) -> None:
        self.authorization_urls.append(authorization_url)
        async with httpx2.AsyncClient(follow_redirects=False) as http:
            response = await http.get(authorization_url)
        if response.status_code != 302:
            raise RuntimeError(f"authorization refused: {response.status_code} {response.text}")
        query = parse_qs(urlsplit(response.headers["location"]).query)
        if "code" not in query:
            raise RuntimeError(f"authorization refused: {query.get('error')}")
        self._result = AuthorizationCodeResult(
            code=query["code"][0],
            state=query.get("state", [None])[0],
            iss=query.get("iss", [None])[0],
        )

    async def callback(self) -> AuthorizationCodeResult:
        if self._result is None:
            raise RuntimeError("the browser step did not run")
        result, self._result = self._result, None
        return result


def platform_auth(
    mcp_url: str, client_id: str, client_secret: str, redirect_uri: str
) -> tuple[OAuthClientProvider, MemoryTokenStorage, ScriptedBrowser]:
    """An SDK OAuth provider for a client registered by hand, with a scripted browser."""
    client_info = OAuthClientInformationFull(
        client_id=client_id,
        client_secret=client_secret,
        redirect_uris=[AnyUrl(redirect_uri)],
        token_endpoint_auth_method="client_secret_basic",
        grant_types=["authorization_code", "refresh_token"],
        response_types=["code"],
    )
    storage = MemoryTokenStorage(client_info)
    browser = ScriptedBrowser()
    provider = OAuthClientProvider(
        server_url=mcp_url,
        client_metadata=OAuthClientMetadata(
            redirect_uris=[AnyUrl(redirect_uri)],
            token_endpoint_auth_method="client_secret_basic",
            grant_types=["authorization_code", "refresh_token"],
        ),
        storage=storage,
        redirect_handler=browser.open,
        callback_handler=browser.callback,
    )
    return provider, storage, browser
