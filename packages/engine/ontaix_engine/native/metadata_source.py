"""What the native engine reads from the data plane: metadata, profiles, join checks and plans.

Every method runs aggregate or catalog queries only, through the data plane, within its limits. The
native engine never receives a client row: profiles carry counts, a few frequent values of columns
with few values, and the latest value of a date.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from ontaix_engine.models.catalog import CatalogTable, TableRef
from ontaix_engine.models.profile import JoinProfile, TableProfile


class JoinProfiler(Protocol):
    """The aggregate evidence needed for a directed relationship check."""

    def join_profile(
        self, from_table: TableRef, from_column: str, to_table: TableRef, to_column: str
    ) -> JoinProfile:
        """How many values of ``from_column`` find no match in ``to_column``, and both types."""
        ...


@runtime_checkable
class DraftProfiler(Protocol):
    """Optional narrower read for one question. Discovery always uses the full profile."""

    def draft_profile(self, table: CatalogTable) -> TableProfile | None:
        """Return fields with examples, or None when no field has eligible values."""
        ...


class MetadataSource(JoinProfiler, Protocol):
    """The data plane, as the native engine sees it."""

    def tables(self, refs: tuple[TableRef, ...]) -> list[CatalogTable]:
        """The columns and types of each table."""
        ...

    def profile(self, table: CatalogTable) -> TableProfile:
        """Row count; filled, distinct and frequent values of each column; the latest date."""
        ...

    def plan(self, sql: str) -> str | None:
        """Return None on approval, a nonblank string for a fixable SQL error, or raise on failure.

        Plan without running the statement. A service failure cannot be fixed by another draft.
        """
        ...
