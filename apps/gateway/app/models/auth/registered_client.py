"""A client registered with the authorization server before it may ask for a token."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Grant = Literal["client_credentials", "authorization_code"]
# OAuth scope-token (RFC 6749, section 3.3): printable ASCII except space, quote and backslash.
Scope = Annotated[str, Field(strict=True, pattern=r"^[\x21\x23-\x5B\x5D-\x7E]+$")]


class RegisteredClient(BaseModel):
    """One registered agent or application and the grant chosen when it was created.

    A client registered for client credentials keeps a secret. A client registered for the
    authorization code grant names its redirect addresses and proves possession with PKCE.
    Public clients remain ineligible until the gateway has sign-in and consent. The registry
    holds only the SHA-256 digest of a secret.
    """

    model_config = ConfigDict(frozen=True)

    client_id: str = Field(min_length=8, max_length=128)
    grant: Grant
    secret_sha256: str | None = None
    redirect_uris: tuple[str, ...] = ()
    organization_id: str
    agent_id: str
    contract_version: str
    allowed_scopes: frozenset[Scope] = frozenset()
    allowed_tools: tuple[str, ...] = ()
    # The agents of Ontaix this client's contract names as receivers of its tasks (mode
    # Automatic). By default no agent is named, so no task is accepted.
    task_receivers: tuple[str, ...] = ()
    # Only for a single-use return to the gateway in the local trial.
    callback_only: bool = False

    def requested_scopes(
        self, scope: str | None, granted: tuple[str, ...] | None = None
    ) -> tuple[str, ...] | None:
        """Return the requested scopes, or None if the registration or grant forbids them.

        An omitted scope starts empty or carries the earlier grant. A change to the registration
        invalidates a grant that includes a scope no longer allowed.
        """
        allowed = self.allowed_scopes
        if granted is not None:
            if not allowed.issuperset(granted):
                return None
            allowed = frozenset(granted)
        if not scope:
            return granted or ()
        requested = tuple(dict.fromkeys(scope.split(" ")))
        return requested if allowed.issuperset(requested) else None

    @model_validator(mode="after")
    def _check_grant(self) -> RegisteredClient:
        if self.grant == "client_credentials" and self.secret_sha256 is None:
            raise ValueError("a client credentials client keeps a secret")
        if self.grant == "authorization_code" and not self.redirect_uris:
            raise ValueError("an authorization code client names at least one redirect address")
        return self
