"""Defects found in profiles: pure functions of counts, no query and no model."""

from __future__ import annotations

from datetime import datetime

from ontaix_engine.models.candidates import DefectFinding, JoinTarget
from ontaix_engine.models.catalog import TableRef
from ontaix_engine.models.profile import JoinProfile, TableProfile

#: A column whose distinct values cover at least this share of its filled rows, without covering all,
#: is meant to identify its rows and repeats a few: the repeats are reported.
NEAR_UNIQUE_SHARE = 0.98

#: A table whose latest date is this many days older than the latest date of the scope is stale.
STALE_AFTER_DAYS = 365


def missing_values(profile: TableProfile, columns: set[str]) -> list[DefectFinding]:
    """Bound columns that are empty on some rows (a key or a required property)."""
    findings = []
    for column in profile.columns:
        name = column.column.name
        if name in columns and 0 < profile.rows - column.filled < profile.rows:
            findings.append(
                DefectFinding(
                    kind="missing_values",
                    table=profile.table,
                    column=name,
                    count=profile.rows - column.filled,
                    detail=f"{column.filled} of {profile.rows} rows filled",
                )
            )
    return findings


def repeated_identifiers(profile: TableProfile, key: tuple[str, ...]) -> list[DefectFinding]:
    """A key that repeats, and columns that are almost unique but repeat a few values."""
    findings = []
    for column in profile.columns:
        name = column.column.name
        extra = column.filled - column.distinct
        if column.filled == 0 or extra <= 0:
            continue
        if name in key and len(key) == 1:
            findings.append(
                DefectFinding(
                    kind="non_unique_key",
                    table=profile.table,
                    column=name,
                    count=extra,
                    detail=f"{column.distinct} distinct values on {column.filled} rows",
                )
            )
        elif column.distinct / column.filled >= NEAR_UNIQUE_SHARE:
            findings.append(
                DefectFinding(
                    kind="near_unique_repeats",
                    table=profile.table,
                    column=name,
                    count=extra,
                    detail=f"{column.distinct} distinct values on {column.filled} rows",
                )
            )
    return findings


def join_defects(
    from_table: TableRef, from_column: str, to_table: TableRef, to_column: str, join: JoinProfile
) -> list[DefectFinding]:
    """Values that refer to nothing, and joins whose two sides have different types."""
    target = JoinTarget(
        table=to_table,
        column=to_column,
        matched=join.rows - join.unmatched,
        missing_targets=join.missing_targets,
    )
    findings = []
    if join.unmatched:
        findings.append(
            DefectFinding(
                kind="orphans",
                table=from_table,
                column=from_column,
                count=join.unmatched,
                target=target,
                detail=f"{join.unmatched} of {join.rows} rows refer to no row of {to_table.qualified}"
                f" ({join.missing_targets} distinct missing values)",
            )
        )
    if join.types_differ and target.matched:
        findings.append(
            DefectFinding(
                kind="mismatched_join_types",
                table=from_table,
                column=from_column,
                count=join.rows,
                target=target,
                detail=f"{join.from_type} refers to {join.to_type} of {to_table.qualified}",
            )
        )
    return findings


def stale_tables(profiles: list[TableProfile], now: datetime) -> list[DefectFinding]:
    """Tables whose latest past date lags far behind the latest past date of the scope.

    Dates after ``now`` (a promised date, the end of a validity) say nothing about freshness and
    are left out.
    """
    latest: dict[TableRef, tuple[datetime, str]] = {}
    for profile in profiles:
        for column in profile.columns:
            moment = _parse(column.latest)
            if (
                moment is not None
                and moment <= now
                and (profile.table not in latest or moment > latest[profile.table][0])
            ):
                latest[profile.table] = (moment, column.column.name)
    if not latest:
        return []
    newest = max(moment for moment, _ in latest.values())
    findings = []
    for table, (moment, column) in latest.items():
        days = (newest - moment).days
        if days >= STALE_AFTER_DAYS:
            findings.append(
                DefectFinding(
                    kind="stale_table",
                    table=table,
                    column=column,
                    count=days,
                    detail=f"latest {column} is {moment.isoformat(sep=' ')}, {days} days before"
                    f" the latest date of the scope",
                )
            )
    return findings


def _parse(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value[:19])
    except ValueError:
        return None
