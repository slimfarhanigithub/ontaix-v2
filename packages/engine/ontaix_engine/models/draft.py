"""What drafting returns: a query with the elements it used, or a refusal that says why."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class DraftedQuery(BaseModel):
    """SQL text drafted for a question. It is not run here: the data plane validates and runs it."""

    model_config = ConfigDict(frozen=True)

    engine: str
    sql: str
    dialect: str
    tables: tuple[str, ...]
    columns: tuple[str, ...]
    confidence: float | None
    executed_by_engine: bool
    attempts: int = 1


class DraftRefused(BaseModel):
    """The engine could not draft a query for the question, with its reason."""

    model_config = ConfigDict(frozen=True)

    engine: str
    reason: str
    missing: tuple[str, ...] = ()
    # A provider may attempt a query before giving up, leaving execution unknown.
    executed_by_engine: bool | None = False
    attempts: int = 1
    # Failed calls and exhausted retries cannot establish that the catalog lacks an answer.
    failed: bool = False
