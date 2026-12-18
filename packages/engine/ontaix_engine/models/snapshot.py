"""The engine's own model, stored with a release so that the release pins it."""

from __future__ import annotations

import hashlib

from pydantic import BaseModel, ConfigDict


class EngineSnapshot(BaseModel):
    """A serialised model of one engine, in that engine's format, with the hash of its content."""

    model_config = ConfigDict(frozen=True)

    engine: str
    format: str
    content: str
    sha256: str

    @classmethod
    def of(cls, engine: str, format: str, content: str) -> EngineSnapshot:
        """Build a snapshot and compute the hash of its content."""
        return cls(
            engine=engine,
            format=format,
            content=content,
            sha256=hashlib.sha256(content.encode()).hexdigest(),
        )
