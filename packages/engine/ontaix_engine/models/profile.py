"""Profiles of tables and joins, computed by aggregate queries of the data plane. No row is kept."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from ontaix_engine.models.catalog import CatalogColumn, TableRef


class ColumnProfile(BaseModel):
    """Counts of one column, its most frequent values when it has few, and its latest value for a date."""

    model_config = ConfigDict(frozen=True)

    column: CatalogColumn
    filled: int = Field(strict=True)
    distinct: int = Field(strict=True)
    values: tuple[str, ...] = ()
    latest: str | None = None


class TableProfile(BaseModel):
    """Counts of one table and of each of its columns."""

    model_config = ConfigDict(frozen=True)

    table: TableRef
    rows: int = Field(strict=True)
    columns: tuple[ColumnProfile, ...]

    def column(self, name: str) -> ColumnProfile | None:
        for profile in self.columns:
            if profile.column.name == name:
                return profile
        return None


class JoinProfile(BaseModel):
    """How the values of one column match the values of the column it refers to."""

    model_config = ConfigDict(frozen=True)

    rows: int = Field(strict=True, ge=0)
    unmatched: int = Field(strict=True, ge=0)
    missing_targets: int = Field(strict=True, ge=0)
    from_type: str
    to_type: str

    @property
    def types_differ(self) -> bool:
        return _family(self.from_type) != _family(self.to_type)


def _family(sql_type: str) -> str:
    """Group validated type names for warnings only. This never approves a conversion."""
    lowered = sql_type.lower()
    if lowered == "bool":
        return "boolean"
    if any(t in lowered for t in ("char", "text", "string")):
        return "text"
    if lowered == "float" or any(t in lowered for t in ("int", "decimal", "numeric", "double", "real")):
        return "number"
    if any(t in lowered for t in ("date", "time")):
        return "time"
    return lowered
