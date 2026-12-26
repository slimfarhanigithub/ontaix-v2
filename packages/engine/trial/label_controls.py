"""Offline scoped-label controls. Only authorized rows contribute to expected counts."""

from collections.abc import Iterator
from typing import NamedTuple

from trial.integer_requests import DOMAINS, PAIRED, linked, release, spec


class Case(NamedTuple):
    name: str
    sql: str
    expected: int | None


def _projection(source: str, expression: str, alias: str, condition: str) -> str:
    return f"SELECT COUNT(*) FROM (SELECT {expression} AS {alias} FROM {source} AS e) AS t WHERE {condition}"


def _related(parents: list[tuple], details: list[tuple]) -> Iterator[Case]:
    r = linked(39)
    districts = {key: district for key, _, _, district in parents}

    def zone_as_area(label: str) -> str:
        return _projection(r.parent_table, "e.district", "quay", f"t.quay = '{label}'")

    def area_as_zone(label: str) -> str:
        return _projection(r.detail.table, "e.quay", "district", f"t.district = '{label}'")

    def both(quay: str, district: str) -> str:
        return f"""WITH entries AS (
 SELECT e.consignment_id AS entry_ref, e.quay AS place FROM {r.detail.table} AS e
), bookings AS (
 SELECT p.consignment_id AS booking_ref, p.district AS place FROM {r.parent_table} AS p
)
SELECT COUNT(*) FROM entries AS a JOIN bookings AS b ON a.entry_ref = b.booking_ref
WHERE a.place = '{quay}' AND b.place = '{district}'"""

    def joined(zone: str) -> str:
        return f"""WITH matched AS (
 SELECT p.district AS zone_name, e.action_code AS tag
 FROM {r.detail.table} AS e JOIN {r.parent_table} AS p ON e.consignment_id = p.consignment_id
)
SELECT COUNT(*) FROM matched AS m WHERE UPPER(m.zone_name) IN ('DELTA', '{zone}') AND m.tag <> 'R'"""

    yield Case(
        "39-zone-as-quay",
        zone_as_area("North Shore"),
        sum(z == "North Shore" for z in districts.values()),
    )
    yield Case("39-quay-as-zone", area_as_zone("Sable"), sum(e[7] == "Sable" for e in details))
    yield Case(
        "39-shared-alias",
        both("Sable", "Canal"),
        sum(e[7] == "Sable" and districts[e[1]] == "Canal" for e in details),
    )
    yield Case(
        "39-joined-zone",
        joined("NORTH SHORE"),
        sum(districts[e[1]] in {"Delta", "North Shore"} and e[3] != "R" for e in details),
    )
    yield Case("39-wrong-zone-as-quay", zone_as_area("Sable"), None)
    yield Case("39-wrong-quay-as-zone", area_as_zone("North Shore"), None)
    yield Case("39-swapped-labels", both("Canal", "Sable"), None)
    yield Case("39-hidden-zone", joined("WESTERN"), None)


def cases(d: int, data: tuple) -> Iterator[Case]:
    """Yield stable SQL and counts for a fixture's visible rows. None requires refusal."""
    if d not in DOMAINS or len(data) != (2 if d in PAIRED else 1):
        raise ValueError("Expected scoped fixture rows for an integer release")
    r = release(d)
    details = data[-1]
    area, code, note = r.fields[7], r.fields[3], r.fields[6]
    first, second = r.permitted_areas[:2]
    hidden = spec(d)["excluded"][-1]
    tag = r.states[1][1]

    def case(name: str, sql: str, expected: int | None = None) -> Case:
        return Case(f"{d}-{name}", sql, expected)

    def projected(expression: str, alias: str, condition: str) -> str:
        return _projection(r.table, expression, alias, condition)

    def plain(label: str) -> str:
        return f"SELECT COUNT(*) FROM {r.table} AS e WHERE e.{area} = '{label}'"

    def outer(label: str) -> str:
        return (
            f"WITH locations AS (SELECT e.{area} AS place FROM {r.table} AS e) "
            f"SELECT COUNT(*) FROM locations AS t WHERE t.place IS NOT DISTINCT FROM '{label}'"
        )

    def lower(label: str) -> str:
        return projected(f"LOWER(e.{area})", area, f"t.{area} = '{label}'")

    def remapped(label: str) -> str:
        return projected(f"e.{code}", area, f"t.{area} = '{label}'")

    def nested(exclude: str) -> str:
        return f"""WITH original AS (
 SELECT e.{code} AS event_code FROM {r.table} AS e
), normalized AS (
 SELECT LOWER(o.event_code) AS tag FROM original AS o
)
SELECT COUNT(*) FROM normalized AS n WHERE n.tag NOT IN ('{tag.lower()}', '{exclude}')"""

    # Baseline direct predicates, ordinary aliases and a two-step derivation.
    yield case("direct", plain(second), sum(row[7] == second for row in details))
    yield case("place", outer(first), sum(row[7] == first for row in details))
    yield case("nested", nested("r"), sum(row[3] not in {tag, "R"} for row in details))
    yield case(
        "open-note",
        projected(f"e.{note}", "memo", f"t.memo IS DISTINCT FROM '{hidden}'"),
        sum(row[6] != hidden for row in details),
    )

    # A physical name used as an alias does not determine the projected vocabulary.
    yield case("lower-area", lower(first.lower()), sum(row[7] == first for row in details))
    yield case(
        "upper-area",
        projected(f"UPPER(e.{area})", area, f"t.{area} IN ('{first.upper()}', '{second.upper()}')"),
        sum(row[7] in {first, second} for row in details),
    )
    yield case("code-as-area", remapped("R"), sum(row[3] == "R" for row in details))
    yield case(
        "note-as-code",
        projected(f"e.{note}", code, f"t.{code} IN ('ok', 'done', 'HOLD')"),
        sum(row[6] in {"ok", "done", "HOLD"} for row in details),
    )

    # Unknown, mismatched and unnormalized labels are invalid even in negative predicates.
    yield case("hidden-direct", plain(hidden))
    yield case("hidden-place", outer(hidden))
    yield case("wrong-case", lower(first))
    yield case("wrong-area-for-code", remapped(first))
    yield case("unknown-nested", nested("x"))
    yield case("unknown-on-left", projected(f"e.{code}", "tag", "'X' <> t.tag"))
    yield case(
        "hidden-as-note",
        projected(f"e.{area}", note, f"UPPER(t.{note}) = UPPER('{hidden}')"),
    )
    yield case(
        "wrong-upper-list",
        projected(f"UPPER(e.{area})", area, f"t.{area} IN ('{first.upper()}', '{second}')"),
    )
    if d in PAIRED:
        yield from _related(data[0], details)
