"""The catalog an engine works from: tables of the data sources and the approved bindings of a release."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class CatalogColumn(BaseModel):
    """One column of a table, as the data plane reports it."""

    model_config = ConfigDict(frozen=True)

    name: str
    type: str


class TableRef(BaseModel):
    """A table of a data source: the federation catalog, the schema and the table name."""

    model_config = ConfigDict(frozen=True)

    source: str
    schema_name: str
    table: str

    def __hash__(self) -> int:
        return hash((self.source, self.schema_name, self.table))

    @property
    def qualified(self) -> str:
        """The three-part name used in the federation dialect."""
        return f"{self.source}.{self.schema_name}.{self.table}"


class CatalogTable(BaseModel):
    """A table with its columns."""

    model_config = ConfigDict(frozen=True)

    ref: TableRef
    columns: tuple[CatalogColumn, ...]
    key: tuple[str, ...] = ()


class ConceptBinding(BaseModel):
    """A concept of the model bound to one table, with the columns of its key."""

    model_config = ConfigDict(frozen=True)

    concept: str
    table: TableRef
    key: tuple[str, ...] = ()
    description: str = ""


class PropertyBinding(BaseModel):
    """A property of a concept bound to one column of the concept's table."""

    model_config = ConfigDict(frozen=True)

    concept: str
    property: str
    column: str
    description: str = ""
    states: tuple[tuple[str, str], ...] = Field(
        default=(), description="For a state property: each state's name and its stored value."
    )


class RelationshipBinding(BaseModel):
    """An approved join: a column of one concept's table that refers to a column of another's."""

    model_config = ConfigDict(frozen=True)

    name: str
    from_concept: str
    to_concept: str
    from_table: TableRef
    from_column: str
    to_table: TableRef
    to_column: str


class Catalog(BaseModel):
    """The release catalog: the only tables, columns and joins a drafted query may use."""

    model_config = ConfigDict(frozen=True)

    concepts: tuple[ConceptBinding, ...]
    properties: tuple[PropertyBinding, ...]
    relationships: tuple[RelationshipBinding, ...] = ()
    tables: tuple[CatalogTable, ...] = Field(
        default=(),
        description="The column types of the bound tables, when the data plane gave them.",
    )

    def table_of(self, concept: str) -> TableRef | None:
        """The table bound to a concept, or None when the concept has no binding."""
        for binding in self.concepts:
            if binding.concept == concept:
                return binding.table
        return None

    def columns_of(self, table: TableRef) -> set[str]:
        """Every column of a table that a property binding or a key names."""
        concepts = {b.concept for b in self.concepts if b.table == table}
        columns = {p.column for p in self.properties if p.concept in concepts}
        for binding in self.concepts:
            if binding.table == table:
                columns.update(binding.key)
        for rel in self.relationships:
            if rel.from_table == table:
                columns.add(rel.from_column)
            if rel.to_table == table:
                columns.add(rel.to_column)
        return columns
