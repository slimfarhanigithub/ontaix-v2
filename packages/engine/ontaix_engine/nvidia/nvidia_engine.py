"""NVIDIA Auto Ontology behind our engine interface, through its REST API.

The engine keeps a model of its own (terms over tables, column attributes over columns, semantic
foreign keys). This adapter turns that model into our candidates, and grounds each concept and
property of the scope with the engine's own retrieval (``question-entity-coverage``), the step its
agents use before they answer.

Its answering agent runs every query it drafts: the ``sql`` event it streams comes just before it
executes the query, and there is no setting that turns execution off. ``executed_by_engine`` says so
on every draft, and its connections must therefore be confined (read-only account, statement
timeout, a resource group per data source).
"""

from __future__ import annotations

import logging
import time
from collections import defaultdict
from collections.abc import Iterator
from typing import Any

import httpx
import yaml

from ontaix_engine.discovery_scope import require_scope
from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.answerability import Answerability
from ontaix_engine.models.candidates import (
    ConceptCandidate,
    DiscoveryResult,
    JoinCandidate,
    NewConceptCandidate,
    PropertyCandidate,
)
from ontaix_engine.models.catalog import Catalog, TableRef
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.models.health import EngineHealth
from ontaix_engine.models.scope import DiscoveryScope
from ontaix_engine.models.snapshot import EngineSnapshot
from ontaix_engine.nvidia.export_model import ExportedAttribute, ExportedModel, ExportedTerm, parse_export
from ontaix_engine.provider_json import complete_response, decode_response, failed_response, unit_score
from ontaix_engine.release import require_bindings
from ontaix_engine.validation import validate_drafted_sql

logger = logging.getLogger(__name__)

ENGINE_NAME = "nvidia-auto-ontology"
SNAPSHOT_FORMAT = "auto-ontology-native-yaml"


class NvidiaEngine:
    """The engine of NVIDIA Auto Ontology, reached on its private network."""

    name = ENGINE_NAME

    def __init__(
        self,
        backend_url: str,
        ingestion_url: str,
        *,
        answerable_coverage: float = 1.0,
        compile_timeout_s: float = 3600.0,
        request_timeout_s: float = 900.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        threshold = unit_score(answerable_coverage)
        if threshold is None:
            raise ValueError("answerable_coverage must be a number between zero and one")
        self._backend = httpx.Client(
            base_url=backend_url.rstrip("/"), timeout=request_timeout_s, transport=transport
        )
        self._ingestion = httpx.Client(base_url=ingestion_url.rstrip("/"), timeout=60.0, transport=transport)
        self._answerable_coverage = threshold
        self._compile_timeout_s = compile_timeout_s

    def discover(self, scope: DiscoveryScope) -> DiscoveryResult:
        """Compile the engine's model, then read its candidates for the tables of the scope."""
        require_scope(scope)
        if not scope.tables:
            return DiscoveryResult(engine=ENGINE_NAME)
        self.compile_and_wait()
        return self.candidates(scope, self.export())

    def compile_and_wait(self) -> None:
        """Ask the engine for a compilation pass and wait until it has finished."""
        before = self._status().get("last_success_at")
        self._call(self._ingestion.post, "/semantic/compile")
        deadline = time.monotonic() + self._compile_timeout_s
        while time.monotonic() < deadline:
            time.sleep(10)
            status = self._status()
            if not status.get("running") and status.get("last_success_at") != before:
                return
            if not status.get("running") and status.get("last_failure_at"):
                raise EngineUnavailableError(f"compilation failed at {status['last_failure_at']}")
        raise EngineUnavailableError("compilation did not finish in time")

    def export(self) -> ExportedModel:
        """The engine's catalog and semantic layer, as one parsed export."""
        try:
            model = parse_export(self.snapshot().content)
            if not model.tables:
                raise EngineUnavailableError("the engine returned no catalog tables")
            return model
        except (yaml.YAMLError, KeyError, TypeError, AttributeError, ValueError):
            raise EngineUnavailableError("the engine returned an unreadable model export") from None

    def candidates(self, scope: DiscoveryScope, model: ExportedModel) -> DiscoveryResult:
        """Our candidates from the engine's model, grounded by the engine's own retrieval."""
        require_scope(scope)
        in_scope = set(scope.tables)
        # A single parent must support the concept, its attributes and the evidence we expose.
        terms = {t.id: t for t in model.terms if len(t.tables) == 1 and t.tables[0] in in_scope}
        if not terms:
            return DiscoveryResult(engine=ENGINE_NAME)
        names: dict[str, list[ExportedTerm]] = defaultdict(list)
        for t in terms.values():
            names[t.name.casefold()].append(t)
        attributes = {key: pair for key, pair in model.attributes.items() if pair[0].id in terms}

        concepts: list[ConceptCandidate] = []
        properties: list[PropertyCandidate] = []
        bound_terms: set[str] = set()
        for spec in scope.concepts:
            term = self._ground_term(spec.name, terms, names, attributes)
            if term is None:
                continue
            bound_terms.add(term.id)
            table = term.tables[0]
            concepts.append(
                ConceptCandidate(
                    concept=spec.name,
                    table=table,
                    key=_key_of(model, table),
                    evidence=f"term {term.name!r} of the engine",
                )
            )
            for prop in spec.properties:
                attribute = self._ground_attribute(f"{prop} of {spec.name}", term, attributes)
                if attribute is None:
                    continue
                column = model.columns[attribute.column_id]
                properties.append(
                    PropertyCandidate(
                        concept=spec.name,
                        property=prop,
                        table=column.table,
                        column=column.name,
                        evidence=f"attribute {attribute.name!r} of term {term.name!r}",
                    )
                )

        joins: list[JoinCandidate] = []
        for fk in model.foreign_keys:
            source_column = model.columns.get(fk.column_id)
            target = attributes.get(fk.attribute_id)
            if source_column is None or target is None:
                continue
            target_column = model.columns.get(target[1].column_id)
            if target_column is None:
                continue
            if source_column.table not in in_scope or target_column.table not in in_scope:
                continue
            joins.append(
                JoinCandidate(
                    from_table=source_column.table,
                    from_column=source_column.name,
                    to_table=target_column.table,
                    to_column=target_column.name,
                    confirmed_by_data=fk.join_verified,
                )
            )

        new_concepts = tuple(
            NewConceptCandidate(name=t.name, table=t.tables[0], description=t.description)
            for t in terms.values()
            if t.id not in bound_terms
        )
        return DiscoveryResult(
            engine=ENGINE_NAME,
            concepts=tuple(concepts),
            properties=tuple(properties),
            joins=tuple(joins),
            new_concepts=new_concepts,
        )

    def draft_query(self, question: str, catalog: Catalog) -> DraftedQuery | DraftRefused:
        """Ask the engine's agent. It drafts from its own model and runs its query before it answers."""
        require_bindings(catalog)
        preview_seen = False
        for event in self._stream("/api/chat/completions", {"question": question}):
            kind = event.get("type")
            if kind == "sql":
                # This event precedes execution. A later result can abandon or replace it.
                preview_seen |= bool(_text_field(event, "sql").strip())
            elif kind == "result":
                answer = event.get("answer")
                if answer is None:
                    answer = {}
                if not isinstance(answer, dict) or failed_response(answer):
                    raise EngineUnavailableError("invalid drafting result")
                sql = _text_field(answer, "sql_code").strip()
                response = _text_field(answer, "response").strip()
                if preview_seen and not sql and not response:
                    raise EngineUnavailableError("missing final drafting answer")
                # The answer is complete here. Optional chart events carry no further SQL.
                break
            elif kind == "error":
                return DraftRefused(
                    engine=ENGINE_NAME,
                    reason="The engine failed to draft a query.",
                    executed_by_engine=None,
                    failed=True,
                )
        else:
            raise EngineUnavailableError("drafting stream ended without a result")
        if not sql:
            return DraftRefused(
                engine=ENGINE_NAME,
                reason=response or "empty drafting response",
                executed_by_engine=None,
                failed=not response,
            )
        check = validate_drafted_sql(sql, catalog)
        return DraftedQuery(
            engine=ENGINE_NAME,
            sql=sql,
            dialect="trino",
            tables=check.tables,
            columns=check.columns,
            confidence=None,
            executed_by_engine=True,
        )

    def check_answerable(self, question: str, catalog: Catalog) -> Answerability:
        """The engine's coverage grade of the question over its own model."""
        require_bindings(catalog)
        data = self._coverage(question)
        coverage = unit_score(data.get("coverage"))
        gaps = data.get("uncovered_entities", [])
        if (
            coverage is None
            or not isinstance(gaps, list)
            or not all(isinstance(item, str) and item.strip() for item in gaps)
            or (coverage == 1 and gaps)
            or (coverage < self._answerable_coverage and not gaps)
        ):
            raise EngineUnavailableError("invalid answerability evidence")
        return Answerability(
            engine=ENGINE_NAME,
            answerable=not gaps,
            missing=tuple(item.strip() for item in gaps),
            # A rounded display must not claim full coverage alongside a gap.
            coverage=float(coverage) if unit_score(float(coverage)) == coverage else None,
        )

    def snapshot(self) -> EngineSnapshot:
        response = self._call(self._backend.post, "/api/model/export", json={})
        return EngineSnapshot.of(ENGINE_NAME, SNAPSHOT_FORMAT, response.text)

    def restore(self, snapshot: EngineSnapshot) -> None:
        if snapshot.engine != ENGINE_NAME or snapshot.format != SNAPSHOT_FORMAT:
            raise ValueError(f"not a snapshot of {ENGINE_NAME}: {snapshot.engine}/{snapshot.format}")
        self._call(
            self._backend.post,
            "/api/model/import",
            params={"replace": "true", "embed": "true"},
            content=snapshot.content.encode(),
            headers={"Content-Type": "application/x-yaml"},
        )

    def health(self) -> EngineHealth:
        try:
            response = self._backend.get("/api/health")
        except httpx.HTTPError:
            return EngineHealth(engine=ENGINE_NAME, available=False, detail="health check unavailable")
        return EngineHealth(
            engine=ENGINE_NAME,
            available=response.status_code == 200,
            detail=f"GET /api/health answered {response.status_code}",
        )

    def _ranked(self, phrase: str) -> list[dict[str, Any]]:
        rows = self._coverage(phrase).get("candidates")
        if not isinstance(rows, list):
            raise EngineUnavailableError("invalid entity candidates")
        candidates = []
        for row in rows:
            if not isinstance(row, dict):
                raise EngineUnavailableError("invalid entity candidates")
            if not complete_response(row):
                continue
            if any(
                row.get(k) is not None and not isinstance(row[k], str) for k in ("id", "term", "attribute")
            ) or not any((row.get(k) or "").strip() for k in ("id", "term")):
                raise EngineUnavailableError("invalid entity candidates")
            candidates.append(row)
        if rows and not candidates:
            raise EngineUnavailableError("entity retrieval returned only failed candidates")
        return candidates

    def _ground_term(
        self,
        concept: str,
        terms: dict[str, ExportedTerm],
        names: dict[str, list[ExportedTerm]],
        attributes: dict[str, tuple[ExportedTerm, ExportedAttribute]],
    ) -> ExportedTerm | None:
        for candidate in self._ranked(concept):
            key = candidate.get("id")
            label = (candidate.get("term") or "").casefold()
            if key:
                if key in attributes:
                    term, attr = attributes[key]
                    if not _label_matches(candidate.get("attribute"), attr.name):
                        continue
                elif key in terms and not candidate.get("attribute"):
                    term = terms[key]
                else:
                    continue
                if label and label != term.name.casefold():
                    continue
                return term
            matches = names.get(label, [])
            if len(matches) == 1 and not candidate.get("attribute"):
                return matches[0]
        return None

    def _ground_attribute(
        self, phrase: str, parent: ExportedTerm, attributes: dict[str, tuple[ExportedTerm, ExportedAttribute]]
    ) -> ExportedAttribute | None:
        for candidate in self._ranked(phrase):
            entry = attributes.get(candidate.get("id") or "")
            if entry is None or entry[0] is not parent:
                continue
            if _label_matches(candidate.get("term"), parent.name) and _label_matches(
                candidate.get("attribute"), entry[1].name
            ):
                return entry[1]
        return None

    def _coverage(self, question: str) -> dict[str, Any]:
        """Failure to grade is an availability error. Keep source content out of exceptions."""
        try:
            response = self._backend.post("/api/question-entity-coverage", json={"question": question})
            if response.status_code != 200:
                raise EngineUnavailableError(f"entity coverage answered {response.status_code}")
            payload = decode_response(response.content)
        except (httpx.HTTPError, ValueError):
            raise EngineUnavailableError("entity coverage unavailable") from None
        if (
            not isinstance(payload, dict)
            or not complete_response(payload)
            or not isinstance(payload.get("data"), dict)
            or not complete_response(payload["data"])
        ):
            raise EngineUnavailableError("invalid entity coverage response")
        return payload["data"]

    def _status(self) -> dict[str, Any]:
        return self._call(self._ingestion.get, "/semantic/status").json()

    def _stream(self, path: str, body: dict[str, Any]) -> Iterator[dict[str, Any]]:
        try:
            with self._backend.stream("POST", path, json=body) as response:
                if response.status_code != 200:
                    raise EngineUnavailableError(f"{path} answered {response.status_code}")
                for line in response.iter_lines():
                    if not line.startswith("data:"):
                        continue
                    payload = line.removeprefix("data:").strip()
                    if payload == "[DONE]":
                        return
                    event = decode_response(payload)
                    if not isinstance(event, dict) or (
                        event.get("type") != "error" and failed_response(event)
                    ):
                        raise EngineUnavailableError("invalid drafting event")
                    yield event
        except (httpx.HTTPError, ValueError):
            raise EngineUnavailableError("drafting stream unavailable") from None

    @staticmethod
    def _call(method: Any, path: str, **kwargs: Any) -> httpx.Response:
        try:
            response = method(path, **kwargs)
        except httpx.HTTPError:
            raise EngineUnavailableError(f"{path} unavailable") from None
        if response.status_code >= 400:
            raise EngineUnavailableError(f"{path} answered {response.status_code}")
        return response


def _label_matches(label: str | None, expected: str) -> bool:
    return not label or label.casefold() == expected.casefold()


def _text_field(event: dict[str, Any], key: str) -> str:
    value = event.get(key)
    if value is None:
        return ""
    if not isinstance(value, str):
        raise EngineUnavailableError(f"invalid drafting field {key}")
    return value


def _key_of(model: ExportedModel, table: TableRef) -> tuple[str, ...]:
    for table_id, ref in model.tables.items():
        if ref == table:
            return model.table_keys.get(table_id, ())
    return ()
