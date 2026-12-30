"""The native engine: metadata and profiles from the data plane, mapping and drafting by a model.

Discovery reads the columns and the profiles of the tables of the scope, asks the model to bind each
concept to a table, each property to a column and each relationship to a join, and checks every join
against the data. Drafting gives the model the release catalog, checks its SQL with sqlglot against
that catalog and asks the planner for a plan without running it. The limit ``max_attempts`` includes
the first draft and at most three corrections. Only the data plane executes queries.

The native engine keeps no model of its own: its model is the release catalog it is given, so its
snapshot is empty.
"""

from __future__ import annotations

import json
import logging
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from pydantic import ValidationError

from ontaix_engine.discovery_scope import InventoryError, require_scope
from ontaix_engine.draft_sources import PRESERVE_REFERENCE
from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.key_types import text_joins, with_current_types
from ontaix_engine.models.answerability import Answerability
from ontaix_engine.models.candidates import (
    ConceptCandidate,
    DefectFinding,
    DiscoveryResult,
    JoinCandidate,
    NewConceptCandidate,
    PropertyCandidate,
)
from ontaix_engine.models.catalog import Catalog, CatalogTable, TableRef
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.models.health import EngineHealth
from ontaix_engine.models.profile import ColumnProfile, TableProfile
from ontaix_engine.models.scope import ConceptSpec, DiscoveryScope, RelationshipSpec
from ontaix_engine.models.snapshot import EngineSnapshot
from ontaix_engine.native import aggregate, defects, inventory, prompts, references
from ontaix_engine.native.chat_model import ChatModel, ChatModelError
from ontaix_engine.native.discovery_parents import DiscoveryParents
from ontaix_engine.native.metadata_source import DraftProfiler, MetadataSource
from ontaix_engine.provider_json import complete_proposal, unit_score, without_draft
from ontaix_engine.release import names_visible_binding, require_bindings, table_identity
from ontaix_engine.validation import resolve_drafted_sql

logger = logging.getLogger(__name__)

ENGINE_NAME = "native"
SNAPSHOT_FORMAT = "native-stateless"

#: Frequent values shown to the model for a column with at most this many distinct values.
MAX_VALUES_SHOWN = 12


def _source_read[T](read: Callable[[], T]) -> T:
    """Keep driver details out of the public error, including its exception chain."""
    try:
        return read()
    except (InventoryError, LookupError, ValidationError):
        message = "The source inventory is incomplete or inconsistent."
    except Exception:
        message = "The source inventory is unavailable."
    # Even a suppressed context would retain the driver error.
    raise EngineUnavailableError(message)


def _for_discovery(
    source: MetadataSource, refs: tuple[TableRef, ...]
) -> tuple[dict[TableRef, CatalogTable], dict[TableRef, TableProfile]]:
    tables = inventory.read_tables(source, refs)
    profiles = {ref: source.profile(table) for ref, table in tables.items()}
    inventory.require_profiles(tables, profiles)
    return tables, profiles


def _listing(source: MetadataSource, refs: tuple[TableRef, ...]) -> tuple[CatalogTable, ...]:
    # Finish reading the listing before using even one table from it.
    tables = tuple(source.tables(refs))
    for table in tables:
        inventory.require_materialized(table)
    return tables


def _examples(source: MetadataSource, table: CatalogTable) -> dict[str, ColumnProfile | None] | None:
    try:
        profile = source.draft_profile(table) if isinstance(source, DraftProfiler) else source.profile(table)
    except (InventoryError, ValidationError):
        # Invalid optional counts supply no hints. Operational errors must stop the request.
        return None
    return inventory.profile_fields(profile, table.ref)


class NativeEngine:
    """Our own engine, built on the data plane and one language model."""

    name = ENGINE_NAME

    def __init__(
        self,
        model: ChatModel,
        source: MetadataSource,
        *,
        max_attempts: int = 3,
        single_aggregate: bool = False,
    ) -> None:
        if type(max_attempts) is not int or not 1 <= max_attempts <= 4:
            raise ValueError("Allow one initial draft and at most three corrections.")
        if type(single_aggregate) is not bool:
            raise ValueError("The single aggregate option must be a boolean.")
        self._single_aggregate = single_aggregate
        self._model = model
        self._source = source
        self._max_attempts = max_attempts

    def discover(self, scope: DiscoveryScope, now: datetime | None = None) -> DiscoveryResult:
        """Bind the concepts, properties and relationships of the scope, then check the data."""
        require_scope(scope)
        if not scope.tables:
            return DiscoveryResult(engine=ENGINE_NAME)
        tables, profiles = _source_read(lambda: _for_discovery(self._source, scope.tables))

        concepts = self._bind_concepts(scope, tables, profiles) if scope.concepts else []
        parents = DiscoveryParents(concepts, tables)
        bound = parents.bound
        properties: list[PropertyCandidate] = []
        for spec in scope.concepts:
            parent = bound.get(spec.name)
            if parent is not None and spec.properties:
                properties.extend(self._bind_properties(spec, profiles[parent]))

        findings: list[DefectFinding] = []
        joins: list[JoinCandidate] = []
        for rel in scope.relationships:
            left, right = bound.get(rel.from_concept), bound.get(rel.to_concept)
            if left is None or right is None:
                continue
            join = self._bind_join(rel, profiles[left], profiles[right])
            if join is None:
                continue
            from_column, to_column = join
            try:
                check = inventory.read_join(
                    self._source, profiles[left], from_column, profiles[right], to_column
                )
            except InventoryError:
                raise EngineUnavailableError(
                    "The relationship evidence is incomplete or inconsistent."
                ) from None
            joins.append(
                JoinCandidate(
                    from_table=left,
                    from_column=from_column,
                    to_table=right,
                    to_column=to_column,
                    confirmed_by_data=check.rows > check.unmatched,
                    relationship=rel.name,
                )
            )
            findings.extend(defects.join_defects(left, from_column, right, to_column, check))

        findings.extend(references.mismatched_references(self._source, profiles, parents.keys, joins))
        findings.extend(parents.findings(profiles, properties))
        findings.extend(defects.stale_tables(list(profiles.values()), now or datetime.now(UTC)))

        bound_tables = {c.table for c in concepts}
        return DiscoveryResult(
            engine=ENGINE_NAME,
            concepts=tuple(concepts),
            properties=tuple(properties),
            joins=tuple(joins),
            new_concepts=tuple(
                NewConceptCandidate(name=ref.table, table=ref)
                for ref in tables
                if ref not in bound_tables and profiles[ref].rows > 0
            ),
            defects=tuple(findings),
        )

    def draft_query(self, question: str, catalog: Catalog) -> DraftedQuery | DraftRefused:
        """Draft SQL from the catalog; check it and plan it; send the errors back to the model."""
        catalog_text, typed_catalog = self._catalog_context(catalog)
        feedback = ""
        preserve_reference = False
        for attempt in range(1, self._max_attempts + 1):
            user = f"Catalog:\n{catalog_text}\n\nQuestion: {question}{feedback}"
            try:
                answer = self._model.complete_json(prompts.DRAFT_QUERY, user)
            except ChatModelError:
                return DraftRefused(
                    engine=ENGINE_NAME, reason="unusable drafting response", attempts=attempt, failed=True
                )
            sql = answer.get("sql")
            verdict = _answerability(answer, catalog)
            if verdict is not None and not verdict.answerable and sql in (None, ""):
                return DraftRefused(
                    engine=ENGINE_NAME,
                    reason="the catalog cannot answer the question",
                    missing=verdict.missing,
                    attempts=attempt,
                )
            if verdict is None or not verdict.answerable or not isinstance(sql, str) or not sql.strip():
                return DraftRefused(
                    engine=ENGINE_NAME, reason="incomplete drafting response", attempts=attempt, failed=True
                )
            sql = sql.strip().rstrip(";")
            check, query = resolve_drafted_sql(sql, typed_catalog)
            errors = list(check.errors)
            if check.ok and self._single_aggregate and not aggregate.single_aggregate(query):
                errors.append(aggregate.FEEDBACK)
            elif check.ok:
                try:
                    plan_error = self._source.plan(sql)
                    if plan_error is not None and (not isinstance(plan_error, str) or not plan_error.strip()):
                        raise ValueError("invalid planner reply")
                except Exception:
                    # An operational failure cannot establish a gap or justify
                    # another provider request. Never pass on driver diagnostics.
                    return DraftRefused(
                        engine=ENGINE_NAME,
                        reason="the query plan could not be validated",
                        attempts=attempt,
                        failed=True,
                    )
                if plan_error is None:
                    confidence = unit_score(answer.get("confidence"))
                    return DraftedQuery(
                        engine=ENGINE_NAME,
                        sql=sql,
                        dialect="trino",
                        tables=check.tables,
                        columns=check.columns,
                        confidence=float(confidence) if confidence is not None else None,
                        executed_by_engine=False,
                        attempts=attempt,
                    )
                errors.append("the planner refused it. Check Trino syntax, argument types and grouping.")
            # Keep the fixed key rule through a second rejection. Never retain old
            # SQL, provider text or raw planner diagnostics in the prompt history.
            feedback = f"\n\nYour previous SQL was:\n{sql}\nIt was refused:\n- " + "\n- ".join(errors)
            if PRESERVE_REFERENCE in errors:
                preserve_reference = True
            elif preserve_reference:
                feedback += f"\n\nKeep this rule from the earlier attempt: {PRESERVE_REFERENCE}."
        unit = "attempt" if self._max_attempts == 1 else "attempts"
        return DraftRefused(
            engine=ENGINE_NAME,
            reason=f"no valid query after {self._max_attempts} {unit}",
            attempts=self._max_attempts,
            failed=True,
        )

    def check_answerable(self, question: str, catalog: Catalog) -> Answerability:
        catalog_text, _ = self._catalog_context(catalog)
        user = f"Catalog:\n{catalog_text}\n\nQuestion: {question}"
        try:
            answer = self._model.complete_json(prompts.CHECK_ANSWERABLE, user)
        except ChatModelError:
            raise EngineUnavailableError("The answerability check failed.") from None
        verdict = _answerability(answer, catalog)
        if verdict is None or answer.get("sql") not in (None, ""):
            raise EngineUnavailableError("The model returned an invalid answerability verdict.")
        return verdict

    def snapshot(self) -> EngineSnapshot:
        return EngineSnapshot.of(ENGINE_NAME, SNAPSHOT_FORMAT, "")

    def restore(self, snapshot: EngineSnapshot) -> None:
        if snapshot.engine != ENGINE_NAME or snapshot.format != SNAPSHOT_FORMAT:
            raise ValueError(f"not a snapshot of {ENGINE_NAME}: {snapshot.engine}/{snapshot.format}")

    def health(self) -> EngineHealth:
        return EngineHealth(engine=ENGINE_NAME, available=True, detail="no service of its own")

    def _value_hints(
        self, catalog: Catalog, tables: dict[TableRef, CatalogTable]
    ) -> dict[tuple[TableRef, str], tuple[str, ...]]:
        """Request only the properties that need hints, once for this question."""
        parents = {binding.concept: binding.table for binding in catalog.concepts}
        requested: dict[TableRef, set[str]] = {}
        for prop in catalog.properties:
            ref = parents.get(prop.concept)
            if ref is not None and ref in tables and not prop.states:
                requested.setdefault(ref, set()).add(prop.column)

        hints: dict[tuple[TableRef, str], tuple[str, ...]] = {}
        for ref, wanted in requested.items():
            columns = tables[ref].columns
            selected = tuple(c for c in columns if c.name in wanted)
            if not selected:
                continue
            request = CatalogTable(ref=ref, columns=selected)
            fields = _source_read(lambda request=request: _examples(self._source, request))
            if fields is None:
                continue
            for column in selected:
                field = fields.get(inventory.field_key(column.name))
                if (
                    field is not None
                    and field.column == column
                    and field.values
                    and field.distinct <= MAX_VALUES_SHOWN
                ):
                    hints[ref, column.name] = field.values
        return hints

    def _propose(self, system: str, user: str) -> dict[str, Any]:
        """An unavailable discovery call cannot establish that the scope has no bindings."""
        try:
            answer = self._model.complete_json(system, user)
        except ChatModelError:
            raise EngineUnavailableError("The discovery proposal failed.") from None
        if not without_draft(answer):
            raise EngineUnavailableError("The discovery proposal failed.")
        return answer

    def _bind_concepts(
        self,
        scope: DiscoveryScope,
        tables: dict[TableRef, CatalogTable],
        profiles: dict[TableRef, TableProfile],
    ) -> list[ConceptCandidate]:
        listing = "\n".join(
            f"{ref.qualified} ({profiles[ref].rows} rows): " + ", ".join(c.name for c in table.columns)
            for ref, table in tables.items()
        )
        concepts = "\n".join(
            f"- {c.name}: {c.description} Properties: {', '.join(c.properties)}" for c in scope.concepts
        )
        answer = self._propose(prompts.BIND_CONCEPTS, f"Concepts:\n{concepts}\n\nTables:\n{listing}")
        by_name = {ref.qualified.lower(): ref for ref in tables}
        requested = {spec.name for spec in scope.concepts}
        candidates = []
        for concept, name, item in _locations(answer, "concept", "table", requested, set(by_name)):
            ref = by_name[name]
            # A partial composite key would identify different records.
            columns = {c.name for c in tables[ref].columns}
            key = item.get("key")
            if (
                not isinstance(key, list)
                or not all(isinstance(k, str) and k in columns for k in key)
                or len(set(key)) != len(key)
            ):
                key = []
            reason = item.get("reason")
            candidates.append(
                ConceptCandidate(
                    concept=concept,
                    table=ref,
                    key=tuple(key),
                    evidence=reason if isinstance(reason, str) else "",
                )
            )
        return list(dict.fromkeys(candidates))

    def _bind_properties(self, spec: ConceptSpec, profile: TableProfile) -> list[PropertyCandidate]:
        user = (
            f"Concept: {spec.name}. {spec.description}\nProperties: {', '.join(spec.properties)}\n\n"
            f"Table {profile.table.qualified} ({profile.rows} rows):\n{_columns_text(profile)}"
        )
        answer = self._propose(prompts.BIND_PROPERTIES, user)
        names = {c.column.name for c in profile.columns}
        parent = {"concept": spec.name, "table": profile.table.qualified}
        candidates: dict[tuple[str, str], PropertyCandidate] = {}
        for prop, column, _ in _locations(answer, "property", "column", set(spec.properties), names, parent):
            candidates[prop, column] = PropertyCandidate(
                concept=spec.name, property=prop, table=profile.table, column=column
            )
        return list(candidates.values())

    def _bind_join(
        self, relationship: RelationshipSpec, left: TableProfile, right: TableProfile
    ) -> tuple[str, str] | None:
        user = (
            f"Relationship: {relationship.name}\n\nFirst table {left.table.qualified}:\n"
            f"{_columns_text(left)}\n\nSecond table {right.table.qualified}:\n{_columns_text(right)}"
        )
        answer = self._propose(prompts.BIND_RELATIONSHIP, user)
        parents = {
            "relationship": relationship.name,
            "from_concept": relationship.from_concept,
            "to_concept": relationship.to_concept,
            "from_table": left.table.qualified,
            "to_table": right.table.qualified,
        }
        if not {"from_column", "to_column"} <= answer.keys():
            raise EngineUnavailableError("The relationship proposal was incomplete.")
        if not _matches_parent(answer, parents):
            return None
        from_column, to_column = answer.get("from_column"), answer.get("to_column")
        if not isinstance(from_column, str) or not isinstance(to_column, str):
            return None
        if left.column(from_column) is None or right.column(to_column) is None:
            return None
        return from_column, to_column

    def _catalog_context(self, catalog: Catalog) -> tuple[str, Catalog]:
        require_bindings(catalog)
        refs = dict.fromkeys(b.table for b in catalog.concepts)
        fallback = _unambiguous_tables(catalog, catalog.tables)
        expected = {table_identity(ref): ref for ref in refs}
        current = []
        listed = _source_read(lambda: _listing(self._source, tuple(refs)))
        for table in listed:
            parent = expected.get(table_identity(table.ref))
            if parent is None:
                continue
            if table.ref != parent:
                raise EngineUnavailableError("The catalog has ambiguous table metadata.")
            current.append(table)
        tables = _unambiguous_tables(catalog, tuple(current))
        hints = self._value_hints(catalog, tables)
        types = {(t.ref, c.name): c.type for t in tables.values() for c in t.columns}
        # Types guide comparison, never permission. Only the release supplies allowed bindings.
        release = catalog.model_copy(update={"tables": tuple(fallback.values())})
        typed_catalog = with_current_types(release, tables)
        lines: list[str] = []
        for binding in catalog.concepts:
            key = f" key ({', '.join(binding.key)})" if binding.key else ""
            concept = f"Concept {binding.concept}: table {binding.table.qualified}{key}"
            lines.append(concept + _definition(binding.description))
            for prop in catalog.properties:
                if prop.concept != binding.concept:
                    continue
                field = binding.table, prop.column
                detail = f" {types[field]}" if field in types else ""
                if prop.states:
                    detail += "; states " + _state_text(prop.states)
                elif field in hints:
                    detail += "; values " + ", ".join(json.dumps(v) for v in hints[field])
                lines.append(f"  - {prop.property}: {prop.column}{detail}{_definition(prop.description)}")
        if catalog.relationships:
            lines.append("Joins:")
            pairs = text_joins(typed_catalog)
            for rel in catalog.relationships:
                left = f"{rel.from_table.qualified}.{rel.from_column}"
                right = f"{rel.to_table.qualified}.{rel.to_column}"
                a = (rel.from_table, rel.from_column.lower())
                b = (rel.to_table, rel.to_column.lower())
                if (a, b) in pairs:
                    right = f"CAST({right} AS VARCHAR)"
                elif (b, a) in pairs:
                    left = f"CAST({left} AS VARCHAR)"
                lines.append(f"  - {rel.name}: {left} = {right}")
        return "\n".join(lines), typed_catalog


def _matches_parent(data: dict[str, Any], expected: dict[str, str]) -> bool:
    for key, name in expected.items():
        value = data.get(key, name)
        if not isinstance(value, str):
            return False
        if key in {"table", "from_table", "to_table"}:
            if value.lower() != name.lower():
                return False
        elif value != name:
            return False
    return True


def _locations(
    answer: dict[str, Any],
    label: str,
    location: str,
    requested: set[str],
    allowed: set[str],
    parent: dict[str, str] | None = None,
) -> list[tuple[str, str, dict[str, Any]]]:
    """A failed row needs a usable alternative for that label or an explicit null."""
    if "bindings" not in answer:
        raise EngineUnavailableError("The discovery response was incomplete.")
    bindings = answer["bindings"]
    if not isinstance(bindings, list):
        raise EngineUnavailableError("The discovery response was incomplete.")
    matches = not parent or _matches_parent(answer, parent)
    accepted = []
    failed: set[str] = set()
    resolved: set[str] = set()
    any_failure = False
    for item in bindings:
        if not isinstance(item, dict):
            any_failure = True
            continue
        name = item.get(label)
        if not isinstance(name, str) or not name.strip():
            any_failure = True
            continue
        value = item.get(location)
        if (
            not without_draft(item)
            or location not in item
            or (value is not None and (not isinstance(value, str) or not value.strip()))
        ):
            any_failure = True
            if name in requested:
                failed.add(name)
            continue
        if name not in requested or not matches or (parent and not _matches_parent(item, parent)):
            continue
        if value is None:
            resolved.add(name)
            continue
        field = value.lower() if location == "table" else value
        if field in allowed:
            resolved.add(name)
            accepted.append((name, field, item))
    if failed - resolved or (any_failure and not resolved):
        raise EngineUnavailableError("The discovery proposals failed.")
    return accepted


def _unambiguous_tables(catalog: Catalog, metadata: tuple[CatalogTable, ...]) -> dict[TableRef, CatalogTable]:
    """Never let column order choose a join type or an example for the prompt."""
    endpoints = {
        (ref, inventory.field_key(name))
        for rel in catalog.relationships
        for ref, name in ((rel.from_table, rel.from_column), (rel.to_table, rel.to_column))
    }
    tables: dict[TableRef, CatalogTable] = {}
    for table in metadata:
        if table.ref in tables:
            raise EngineUnavailableError("The catalog has ambiguous table metadata.")
        counts = Counter(inventory.field_key(c.name) for c in table.columns)
        if len(counts) != len(table.columns):
            if any(count > 1 and (table.ref, name) in endpoints for name, count in counts.items()):
                raise EngineUnavailableError("The catalog has ambiguous join metadata.")
            unique = tuple(c for c in table.columns if counts[inventory.field_key(c.name)] == 1)
            table = table.model_copy(update={"columns": unique})
        tables[table.ref] = table
    return tables


def _answerability(answer: dict[str, Any], catalog: Catalog) -> Answerability | None:
    """An incomplete model response cannot establish a catalog gap or authorize a plan."""
    flag, missing = answer.get("answerable"), answer.get("missing", [])
    if (
        not complete_proposal(answer)
        or not isinstance(flag, bool)
        or not isinstance(missing, list)
        or answer.get("executed_by_engine", False) is not False
        or answer.get("plan_validated") is not None
        or answer.get("in_release_catalog", True) is not True
        or answer.get("catalog_errors", []) != []
        or answer.get("figure") is not None
        or answer.get("refused") is not None
    ):
        return None
    if (flag and missing) or (not flag and not missing):
        return None
    if not all(isinstance(item, str) and item.strip() for item in missing):
        return None
    if len({item.strip().casefold() for item in missing}) != len(missing):
        return None
    if missing and names_visible_binding(catalog, missing):
        return None
    return Answerability(engine=ENGINE_NAME, answerable=flag, missing=tuple(item.strip() for item in missing))


def _state_text(states: tuple[tuple[str, str], ...]) -> str:
    """Show plain state names with Trino literals, or keep complex pairs together as JSON."""
    if all(
        name.strip() == name and name and all(c.isalnum() or c in " _-" for c in name) and value.isprintable()
        for name, value in states
    ):
        return ", ".join(name + " = '" + value.replace("'", "''") + "'" for name, value in states)
    return "JSON " + json.dumps([{"label": name, "value": value} for name, value in states])


def _definition(text: str) -> str:
    """Keep each untrusted definition on its binding's line, including Unicode line breaks."""
    return f" | definition={json.dumps(text)}" if text.strip() else ""


def _columns_text(profile: TableProfile) -> str:
    lines = []
    for column in profile.columns:
        values = (
            f"; values {', '.join(json.dumps(v) for v in column.values)}"
            if column.values and column.distinct <= MAX_VALUES_SHOWN
            else ""
        )
        latest = f"; latest {column.latest}" if column.latest else ""
        lines.append(
            f"- {column.column.name} {column.column.type}: filled {column.filled}, "
            f"distinct {column.distinct}{values}{latest}"
        )
    return "\n".join(lines)
