"""The parts of an NVIDIA Auto Ontology model export that discovery needs, read into plain types.

The export (``POST /api/model/export``, native format) holds the catalog it ingested (databases,
schemas, tables, columns with their profiles) and the semantic layer it compiled (terms that
represent tables, column attributes that map columns, semantic foreign keys between columns).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import yaml

from ontaix_engine.models.catalog import TableRef


@dataclass(frozen=True)
class ExportedColumn:
    id: str
    table: TableRef
    name: str
    type: str
    is_unique: bool | None
    is_nullable: bool | None


@dataclass(frozen=True)
class ExportedAttribute:
    id: str
    name: str
    description: str
    column_id: str


@dataclass(frozen=True)
class ExportedTerm:
    id: str
    name: str
    description: str
    synonyms: tuple[str, ...]
    tables: tuple[TableRef, ...]
    attributes: tuple[ExportedAttribute, ...]


@dataclass(frozen=True)
class ExportedForeignKey:
    column_id: str
    attribute_id: str
    method: str
    join_verified: bool


@dataclass
class ExportedModel:
    """Tables, columns, terms and foreign keys of one export, indexed by their identifiers."""

    tables: dict[str, TableRef] = field(default_factory=dict)
    table_keys: dict[str, tuple[str, ...]] = field(default_factory=dict)
    columns: dict[str, ExportedColumn] = field(default_factory=dict)
    terms: list[ExportedTerm] = field(default_factory=list)
    foreign_keys: list[ExportedForeignKey] = field(default_factory=list)

    @property
    def attributes(self) -> dict[str, tuple[ExportedTerm, ExportedAttribute]]:
        return {a.id: (t, a) for t in self.terms for a in t.attributes}


def parse_export(text: str) -> ExportedModel:
    """Read a native-format export of NVIDIA Auto Ontology."""
    document = yaml.safe_load(text) or {}
    model = ExportedModel()
    for database in (document.get("data_layer") or {}).get("databases") or []:
        for schema in database.get("schemas") or []:
            source = schema.get("database_name") or ""
            for table in schema.get("tables") or []:
                ref = TableRef(source=source, schema_name=schema["name"], table=table["name"])
                model.tables[table["id"]] = ref
                model.table_keys[table["id"]] = tuple(table.get("pk") or ())
                for column in table.get("columns") or []:
                    model.columns[column["id"]] = ExportedColumn(
                        id=column["id"],
                        table=ref,
                        name=column["name"],
                        type=str(column.get("type") or ""),
                        is_unique=column.get("is_unique"),
                        is_nullable=column.get("is_nullable"),
                    )
    semantic = document.get("semantic_layer") or {}
    for term in semantic.get("terms") or []:
        model.terms.append(
            ExportedTerm(
                id=term["id"],
                name=term.get("name") or "",
                description=term.get("description") or "",
                synonyms=tuple(term.get("synonyms") or ()),
                tables=tuple(model.tables[t] for t in term.get("represents") or [] if t in model.tables),
                attributes=tuple(
                    ExportedAttribute(
                        id=a["id"],
                        name=a.get("name") or "",
                        description=a.get("description") or "",
                        column_id=a.get("column_id") or "",
                    )
                    for a in term.get("columns_attributes") or []
                ),
            )
        )
    for fk in semantic.get("semantic_fks") or []:
        model.foreign_keys.append(
            ExportedForeignKey(
                column_id=fk["column_id"],
                attribute_id=fk["column_attribute_id"],
                method=str(fk.get("method") or ""),
                join_verified=bool(fk.get("join_verified")),
            )
        )
    return model
