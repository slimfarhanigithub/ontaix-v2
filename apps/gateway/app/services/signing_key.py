"""The key the authorization server signs access tokens with."""

from __future__ import annotations

import logging
import secrets
from typing import Any

import jwt
from cryptography.hazmat.primitives.asymmetric import ec
from jwt.algorithms import ECAlgorithm

logger = logging.getLogger(__name__)

ALGORITHM = "ES256"


class SigningKey:
    """An ECDSA P-256 key pair generated in memory when the process starts.

    The private key never leaves the process and is never written anywhere. The public key is
    published as a JSON Web Key Set so a resource server can check a signature.
    """

    def __init__(self) -> None:
        self._private_key = ec.generate_private_key(ec.SECP256R1())
        self.key_id = secrets.token_urlsafe(12)

    def sign(self, claims: dict[str, Any]) -> str:
        """Return the compact JWS of the claims."""
        return jwt.encode(
            claims,
            self._private_key,
            algorithm=ALGORITHM,
            headers={"kid": self.key_id, "typ": "at+jwt"},
        )

    def decode(self, token: str, *, audience: str, issuer: str) -> dict[str, Any]:
        """Check signature, algorithm, audience, issuer and expiry, and return the claims.

        Raises `jwt.InvalidTokenError` when any check fails.
        """
        header = jwt.get_unverified_header(token)
        if header.get("kid") != self.key_id:
            raise jwt.InvalidTokenError("unknown key")
        return jwt.decode(
            token,
            self._private_key.public_key(),
            algorithms=[ALGORITHM],
            audience=audience,
            issuer=issuer,
            options={"require": ["exp", "iat", "iss", "aud", "sub", "client_id"]},
        )

    def jwks(self) -> dict[str, Any]:
        """The public key as a JSON Web Key Set."""
        jwk = ECAlgorithm.to_jwk(self._private_key.public_key(), as_dict=True)
        jwk.update({"kid": self.key_id, "use": "sig", "alg": ALGORITHM})
        return {"keys": [jwk]}
