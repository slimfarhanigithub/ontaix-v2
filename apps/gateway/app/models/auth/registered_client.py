"""A client registered with the authorization server before it may ask for a token."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Grant = Literal["client_credentials", "authorization_code"]


class RegisteredClient(BaseModel):
    """One registered agent or application and the grant chosen when it was created.

    A client registered for client credentials keeps a secret. A client registered for the
    authorization code grant names its redirect addresses and proves possession with PKCE; it
    may also keep a secret. Only the SHA-256 digest of a secret is held, never the secret.
    """

    model_config = ConfigDict(frozen=True)

    client_id: str = Field(min_length=8, max_length=128)
    grant: Grant
    secret_sha256: str | None = None
    redirect_uris: tuple[str, ...] = ()
    organization_id: str
    agent_id: str
    contract_version: str
    allowed_tools: tuple[str, ...] = ()
    # The agents of Ontaix this client's contract names as receivers of its tasks (mode
    # Automatic). By default no agent is named, so no task is accepted.
    task_receivers: tuple[str, ...] = ()

    @model_validator(mode="after")
    def _check_grant(self) -> RegisteredClient:
        if self.grant == "client_credentials" and self.secret_sha256 is None:
            raise ValueError("a client credentials client keeps a secret")
        if self.grant == "authorization_code" and not self.redirect_uris:
            raise ValueError("an authorization code client names at least one redirect address")
        return self
