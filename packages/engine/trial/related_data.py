"""Synthetic development release. No blind questions, model calls or access to a source."""

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.models.catalog import (
    Catalog,
    CatalogColumn,
    CatalogTable,
    ConceptBinding,
    PropertyBinding,
    RelationshipBinding,
    TableRef,
)
from trial.typed_requests import TYPES, release


def example() -> RelatedRelease:
    r = release(29)
    parent = TableRef(source="memory", schema_name="ops", table="lots")
    detail = TableRef(source="memory", schema_name="ops", table="nursery_movements")
    fields = ("lot_id", "opened_day", "grant_cents", "zone")
    kinds = ("bigint", "date", "bigint", "varchar")
    items = (("Lot", parent, fields, kinds), ("Movement", detail, r.fields, TYPES))
    catalog = Catalog(
        concepts=tuple(
            ConceptBinding(concept=name, table=ref, key=(cols[0],)) for name, ref, cols, _ in items
        ),
        tables=tuple(
            CatalogTable(
                ref=ref,
                columns=tuple(CatalogColumn(name=c, type=t) for c, t in zip(cols, types, strict=True)),
            )
            for _, ref, cols, types in items
        ),
        properties=tuple(
            PropertyBinding(
                concept=name,
                property=c.replace("_", " "),
                column=c,
                states=r.states if ref == detail and c == r.fields[3] else (),
            )
            for name, ref, cols, _ in items
            for c in cols
        ),
        relationships=(
            RelationshipBinding(
                name="Movement belongs to lot",
                from_concept="Movement",
                to_concept="Lot",
                from_table=detail,
                to_table=parent,
                from_column=r.fields[1],
                to_column=fields[0],
            ),
        ),
    )
    return RelatedRelease(
        catalog=catalog,
        revision="dev-01",
        scope="local-parent",
        parent_table=parent.qualified,
        parent_fields=fields,
        permitted_zones=("East", "North"),
        detail=r,
    )


def validate_rows(release: RelatedRelease, parents: list[tuple], details: list[tuple]) -> None:
    """Check all visible keys, domains and flags of an isolated synthetic snapshot."""
    from datetime import date

    from trial.postgres_load import _check
    from trial.typed_reference import is_flag

    def integer(x):
        return type(x) is int and -(2**63) <= x < 2**63

    def day(x):
        return isinstance(x, str) and date.fromisoformat(x).isoformat() == x

    parent_ids = set()
    for key, opened, amount, zone in parents:
        _check(integer(key) and key not in parent_ids and day(opened) and integer(amount))
        _check(zone in release.permitted_zones)
        parent_ids.add(key)
    detail_ids = set()
    r = release.detail
    for identifier, key, when, state, units, total, note, area, flag in details:
        _check(integer(identifier) and identifier not in detail_ids)
        _check(integer(key) and key in parent_ids and day(when) and state in {c for _, c in r.states})
        _check(integer(units) and integer(total) and area in r.permitted_areas)
        _check(note is None or isinstance(note, str))
        _check(flag is is_flag(note, r.definition))
        detail_ids.add(identifier)
