"""Whether a question can be answered from a catalog, and what is missing when it cannot."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class Answerability(BaseModel):
    """The verdict of ``check_answerable``."""

    model_config = ConfigDict(frozen=True)

    engine: str
    answerable: bool
    missing: tuple[str, ...] = ()
    coverage: float | None = None
