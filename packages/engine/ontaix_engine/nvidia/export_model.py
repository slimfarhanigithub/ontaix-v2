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
        """Only attributes with one identifiable parent and a column on that table."""
        return {
            a.id: (t, a)
            for t in self.terms
            if len(t.tables) == 1
            for a in t.attributes
            if (column := self.columns.get(a.column_id)) is not None and column.table == t.tables[0]
        }


def _identifier(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("invalid export identifier")
    return value


def _description(value: object) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError("invalid export description")
    return value


def _identifiers(values: object) -> tuple[str, ...]:
    if values is None:
        return ()
    if not isinstance(values, list):
        raise ValueError("expected an identifier list")
    return tuple(_identifier(item) for item in values)


def parse_export(text: str) -> ExportedModel:
    """Read a native-format export of NVIDIA Auto Ontology."""
    document = yaml.safe_load(text) or {}
    model = ExportedModel()
    # Do not let the order of the export silently decide what an identifier means.
    semantic_ids: set[str] = set()
    seen_tables: set[TableRef] = set()

    def register(key: str) -> str:
        if not isinstance(key, str) or not key.strip() or key in semantic_ids:
            raise ValueError("invalid or duplicate semantic identifier")
        semantic_ids.add(key)
        return key

    for database in (document.get("data_layer") or {}).get("databases") or []:
        for schema in database.get("schemas") or []:
            source = _identifier(schema.get("database_name"))
            for table in schema.get("tables") or []:
                table_id = _identifier(table.get("id"))
                ref = TableRef(
                    source=source,
                    schema_name=_identifier(schema.get("name")),
                    table=_identifier(table.get("name")),
                )
                if table_id in model.tables or ref in seen_tables:
                    raise ValueError("duplicate table identifier")
                seen_tables.add(ref)
                model.tables[table_id] = ref
                keys = _identifiers(table.get("pk"))
                seen_columns: set[str] = set()
                for column in table.get("columns") or []:
                    column_id = _identifier(column.get("id"))
                    name = _identifier(column.get("name"))
                    if column_id in model.columns or name in seen_columns:
                        raise ValueError("duplicate column identifier")
                    seen_columns.add(name)
                    model.columns[column_id] = ExportedColumn(
                        id=column_id,
                        table=ref,
                        name=name,
                        type=str(column.get("type") or ""),
                        is_unique=column.get("is_unique"),
                        is_nullable=column.get("is_nullable"),
                    )
                # A composite key is usable only if every part resolves on this table.
                resolved = []
                for key in keys:
                    names = {key} if key in seen_columns else set()
                    linked = model.columns.get(key)
                    if linked is not None and linked.table == ref:
                        names.add(linked.name)
                    if len(names) != 1:
                        break
                    resolved.append(names.pop())
                model.table_keys[table_id] = tuple(resolved) if len(keys) == len(set(resolved)) else ()
    semantic = document.get("semantic_layer") or {}
    for term in semantic.get("terms") or []:
        represented = _identifiers(term.get("represents"))
        # An unresolved part of a composite term cannot turn it into a single-table term.
        tables = (
            tuple(model.tables[t] for t in represented) if all(t in model.tables for t in represented) else ()
        )
        model.terms.append(
            ExportedTerm(
                id=register(term["id"]),
                name=_identifier(term.get("name")),
                description=_description(term.get("description")),
                synonyms=tuple(term.get("synonyms") or ()),
                tables=tables,
                attributes=tuple(
                    ExportedAttribute(
                        id=register(a["id"]),
                        name=_identifier(a.get("name")),
                        description=_description(a.get("description")),
                        column_id=_identifier(a["column_id"]) if a.get("column_id") is not None else "",
                    )
                    for a in term.get("columns_attributes") or []
                ),
            )
        )
    for fk in semantic.get("semantic_fks") or []:
        model.foreign_keys.append(
            ExportedForeignKey(
                column_id=_identifier(fk.get("column_id")),
                attribute_id=_identifier(fk.get("column_attribute_id")),
                method=str(fk.get("method") or ""),
                join_verified=fk.get("join_verified") is True,
            )
        )
    return model
