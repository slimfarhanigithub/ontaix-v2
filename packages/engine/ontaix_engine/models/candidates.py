"""What discovery returns: candidates that become binding proposals once our own checks have run."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from ontaix_engine.models.catalog import TableRef


class ConceptCandidate(BaseModel):
    """A table proposed as the binding of a concept of the scope."""

    model_config = ConfigDict(frozen=True)

    concept: str
    table: TableRef
    key: tuple[str, ...] = ()
    evidence: str = ""


class PropertyCandidate(BaseModel):
    """A column proposed as the binding of a property of a concept."""

    model_config = ConfigDict(frozen=True)

    concept: str
    property: str
    table: TableRef
    column: str
    evidence: str = ""


class JoinCandidate(BaseModel):
    """A column of one table that refers to a column of another, with whether the data confirmed it."""

    model_config = ConfigDict(frozen=True)

    from_table: TableRef
    from_column: str
    to_table: TableRef
    to_column: str
    confirmed_by_data: bool
    relationship: str | None = None


class NewConceptCandidate(BaseModel):
    """A concept the engine found in the data that the scope does not name."""

    model_config = ConfigDict(frozen=True)

    name: str
    table: TableRef
    description: str = ""


class JoinTarget(BaseModel):
    """The other end of a checked reference and the number of filled rows that matched."""

    model_config = ConfigDict(frozen=True)

    table: TableRef
    column: str = Field(min_length=1)
    matched: int = Field(strict=True, ge=0)
    missing_targets: int = Field(strict=True, ge=0)


class DefectFinding(BaseModel):
    """A defect of the data found during discovery, with its count of records."""

    model_config = ConfigDict(frozen=True)

    kind: str
    table: TableRef
    column: str | None
    count: int = Field(strict=True, ge=0)
    detail: str = ""
    target: JoinTarget | None = None


class DiscoveryResult(BaseModel):
    """Every candidate of one discovery run, and which engine produced them."""

    model_config = ConfigDict(frozen=True)

    engine: str
    concepts: tuple[ConceptCandidate, ...] = ()
    properties: tuple[PropertyCandidate, ...] = ()
    joins: tuple[JoinCandidate, ...] = ()
    new_concepts: tuple[NewConceptCandidate, ...] = ()
    defects: tuple[DefectFinding, ...] = ()
