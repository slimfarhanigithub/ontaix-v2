"""What discovery runs on: the tables of a dataset and the concepts of the connected ontology."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from ontaix_engine.models.catalog import TableRef


class ConceptSpec(BaseModel):
    """A concept of the ontology, by its name, its description and the names of its properties."""

    model_config = ConfigDict(frozen=True)

    name: str
    description: str = ""
    properties: tuple[str, ...] = ()


class RelationshipSpec(BaseModel):
    """A relationship of the ontology between two of its concepts."""

    model_config = ConfigDict(frozen=True)

    name: str
    from_concept: str
    to_concept: str


class DiscoveryScope(BaseModel):
    """The tables discovery may read, and the model it binds them to."""

    model_config = ConfigDict(frozen=True)

    tables: tuple[TableRef, ...]
    concepts: tuple[ConceptSpec, ...] = ()
    relationships: tuple[RelationshipSpec, ...] = ()

    @property
    def sources(self) -> tuple[str, ...]:
        """The data sources of the scope, in the order their tables first appear."""
        return tuple(dict.fromkeys(t.source for t in self.tables))
