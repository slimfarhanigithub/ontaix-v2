"""The truth file of the reference data, read into the scope and the release catalog of trial T-001.

Every expected figure of the trial comes from here. Names of the truth file map to the Trino catalogs
of the trial: ``erp`` (schemas masterdata, purchasing, logistics), ``fin`` (schema dbo), ``wms``
(schema wms) and ``contracts`` (schema files, where the monthly price lists are the view
``price_lists``).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ontaix_engine.models.catalog import (
    Catalog,
    ConceptBinding,
    PropertyBinding,
    RelationshipBinding,
    TableRef,
)
from ontaix_engine.models.scope import ConceptSpec, RelationshipSpec
from trial.evidence_json import read_object

TRUTH_PATH = Path(__file__).resolve().parents[3] / ".engine" / "refdata-out" / "truth.json"

SCHEMAS = {
    "erp": ("masterdata", "purchasing", "logistics"),
    "fin": ("dbo",),
    "wms": ("wms",),
    "contracts": ("files",),
}
_CONTRACT_TABLES = {"price_list": "price_lists"}
_ERP_SCHEMAS = {"masterdata", "purchasing", "logistics"}


def load(path: Path = TRUTH_PATH) -> dict[str, Any]:
    return read_object("reference", path.read_text(encoding="utf-8"))


def in_scope(ref: TableRef) -> bool:
    """The trial can only read the configured schemas of its four synthetic sources."""
    return ref.schema_name in SCHEMAS.get(ref.source, ())


def table_ref(source: str, table: str) -> TableRef:
    """The Trino table of a table name of the truth file."""
    if source == "contracts":
        return TableRef(source="contracts", schema_name="files", table=_CONTRACT_TABLES.get(table, table))
    if source == "wms":
        return TableRef(source="wms", schema_name="wms", table=table)
    schema, _, name = table.partition(".")
    return TableRef(source=source, schema_name=schema, table=name)


def column_ref(qualified: str) -> tuple[TableRef, str]:
    """Resolve exactly one schema, table and column in a reference binding."""
    parts = qualified.split(".")
    if len(parts) != 3 or not all(part.strip() for part in parts):
        raise ValueError("invalid reference column")
    if parts[0] in _ERP_SCHEMAS:
        return TableRef(source="erp", schema_name=parts[0], table=parts[1]), parts[2]
    if parts[0] == "dbo":
        return TableRef(source="fin", schema_name="dbo", table=parts[1]), parts[2]
    if parts[0] == "wms":
        return TableRef(source="wms", schema_name="wms", table=parts[1]), parts[2]
    if parts[0] == "contracts":
        return table_ref("contracts", parts[1]), parts[2]
    raise ValueError("unknown reference schema")


def concepts(truth: dict[str, Any]) -> list[dict[str, Any]]:
    return truth["reference_model"]["concepts"]


def concept_specs(truth: dict[str, Any]) -> tuple[ConceptSpec, ...]:
    return tuple(
        ConceptSpec(name=c["concept"], properties=tuple(p["property"] for p in c["properties"]))
        for c in concepts(truth)
    )


def relationship_specs(truth: dict[str, Any]) -> tuple[RelationshipSpec, ...]:
    """Each relationship, oriented from the table that holds the referring column."""
    specs = []
    tables = {table_ref(c["source"], c["table"]): c["concept"] for c in concepts(truth)}
    for rel in truth["reference_model"]["relationships"]:
        from_table, _ = column_ref(rel["column"])
        to_table, _ = column_ref(rel["refers_to"])
        specs.append(
            RelationshipSpec(
                name=rel["relationship"],
                from_concept=tables[from_table],
                to_concept=tables[to_table],
            )
        )
    return tuple(specs)


def release_catalog(truth: dict[str, Any]) -> Catalog:
    """The release catalog of the trial: the true binding of every concept, property and join."""
    try:
        return _release_catalog(truth)
    except (AttributeError, IndexError, KeyError, TypeError, ValueError):
        # A binding error or model validation error can contain the supplied data.
        raise ValueError("Provide a complete, unambiguous reference release catalog.") from None


def _release_catalog(truth: dict[str, Any]) -> Catalog:
    states: dict[tuple[str, TableRef, str], tuple[tuple[str, str], ...]] = {}
    for entry in truth["states"].values():
        table, column = column_ref(entry["source_property"])
        key = entry["concept"], table, column
        pairs = tuple((item["state"], item["value"]) for item in entry["states"])
        labels = {label.strip().casefold() for label, _ in pairs}
        if key in states or "" in labels or len(labels) != len(pairs):
            raise ValueError("ambiguous state binding")
        states[key] = pairs
    bound: set[tuple[str, TableRef, str]] = set()
    concept_bindings, property_bindings = [], []
    tables: dict[TableRef, str] = {}
    bindings = concepts(truth)
    links = truth["reference_model"]["relationships"]
    if not isinstance(bindings, list) or not bindings or not isinstance(links, list):
        raise ValueError("invalid reference bindings")
    names: set[str] = set()
    physical: set[tuple[str, str, str]] = set()
    for c in bindings:
        ref = table_ref(c["source"], c["table"])
        name = c["concept"].strip().casefold()
        identity = (ref.source.lower(), ref.schema_name.lower(), ref.table.lower())
        if not name or name in names or identity in physical or not ref.table.strip() or not in_scope(ref):
            raise ValueError("missing, ambiguous or out-of-scope reference concept")
        names.add(name)
        physical.add(identity)
        if not isinstance(c["key"], list) or not isinstance(c["properties"], list):
            raise ValueError("invalid reference key or properties")
        keys = {item.strip().lower() for item in c["key"]}
        if "" in keys or len(keys) != len(c["key"]):
            raise ValueError("missing or ambiguous reference key")
        properties = [p["property"].strip().casefold() for p in c["properties"]]
        if not all(properties) or len(set(properties)) != len(properties):
            raise ValueError("missing or ambiguous reference property")
        tables[ref] = c["concept"]
        concept_bindings.append(ConceptBinding(concept=c["concept"], table=ref, key=tuple(c["key"])))
        for p in c["properties"]:
            if not p["column"].strip():
                raise ValueError("missing reference column")
            key = c["concept"], ref, p["column"]
            bound.add(key)
            property_bindings.append(
                PropertyBinding(
                    concept=c["concept"],
                    property=p["property"],
                    column=p["column"],
                    states=states.get(key, ()),
                )
            )
    if not states.keys() <= bound:
        raise ValueError("unbound reference state")
    relationships = []
    relationship_names: set[str] = set()
    for rel in links:
        name = rel["relationship"].strip().casefold()
        if not name or name in relationship_names:
            raise ValueError("missing or ambiguous reference relationship")
        relationship_names.add(name)
        from_table, from_column = column_ref(rel["column"])
        to_table, to_column = column_ref(rel["refers_to"])
        relationships.append(
            RelationshipBinding(
                name=rel["relationship"],
                from_concept=tables[from_table],
                to_concept=tables[to_table],
                from_table=from_table,
                from_column=from_column,
                to_table=to_table,
                to_column=to_column,
            )
        )
    return Catalog(
        concepts=tuple(concept_bindings),
        properties=tuple(property_bindings),
        relationships=tuple(relationships),
    )
