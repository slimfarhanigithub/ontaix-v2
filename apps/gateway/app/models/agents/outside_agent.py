"""An agent built elsewhere that agents of Ontaix may send tasks to."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class OutsideAgent(BaseModel):
    """The approved card of an agent built elsewhere, and where its credential is kept.

    `card_sha256` is the digest of the card's address, skills and authentication when its Owner
    approved it. `secret_name` names the credential in the secret store; the secret itself is
    never held here.
    """

    model_config = ConfigDict(frozen=True)

    name: str
    card_url: str
    card_sha256: str
    secret_name: str | None = None
    callback_client_id: str | None = None
