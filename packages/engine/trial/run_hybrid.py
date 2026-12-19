"""Run the T-001 hybrid experiment on an isolated local trial stack.

Reads the four historical proposals, verifies them on Trino and writes a separate report.
No model calls. The discovery and drafting experiments have separate inputs, as in T-001.
"""

from __future__ import annotations

import argparse
import sys
import time
from collections import Counter
from datetime import datetime
from typing import Any

from ontaix_engine.models.candidates import DiscoveryResult
from ontaix_engine.models.catalog import Catalog, TableRef
from ontaix_engine.models.profile import JoinProfile
from ontaix_engine.native.metadata_source import JoinProfiler
from trial import common, hybrid, questions, rescore, truth
from trial.evidence_json import read_object
from trial.score_discovery import score, score_defects
from trial.score_drafting import score_draft
from trial.trino_source import TrinoMetadataSource


class Source(TrinoMetadataSource):
    """Serial trial calls. A submitted statement is distinct from a source-side query."""

    def __init__(self, port: int, user: str) -> None:
        super().__init__("127.0.0.1", port, user, frequent_values=False)
        self.calls = 0

    def query(self, sql: str) -> list[tuple]:
        self.calls += 1
        return super().query(sql)


class FrozenProbes:
    """Share exact directed counts only on one reader during a frozen trial."""

    def __init__(self, source: JoinProfiler, *, enabled: bool = True) -> None:
        self._source = source
        self._enabled = enabled
        self._counts: dict[tuple[TableRef, str, TableRef, str], JoinProfile] = {}
        self.requests = 0
        self.reused = 0

    def join_profile(
        self, from_table: TableRef, from_column: str, to_table: TableRef, to_column: str
    ) -> JoinProfile:
        key = from_table, from_column, to_table, to_column
        self.requests += 1
        if key in self._counts:
            self.reused += 1
            return self._counts[key]
        counts = self._source.join_profile(*key)
        if self._enabled:
            self._counts[key] = counts
        return counts


def _drafts(engine: str, doc: dict[str, Any]) -> dict[str, hybrid.Draft]:
    name = f"drafting-{engine}"
    payload = rescore.read_run(name, doc)
    rescore.validate_questions(name, payload, doc)
    return {row["id"]: hybrid.read_draft(row, payload["engine"]) for row in payload["rows"]}


def _discovery(engine: str, doc: dict[str, Any]) -> tuple[DiscoveryResult, int]:
    payload = rescore.read_run(f"discovery-{engine}", doc)
    result = DiscoveryResult.model_validate(payload["result"])
    return result.model_copy(update={"defects": ()}), payload["scope_tables"]


def _summary(result: DiscoveryResult, doc: dict[str, Any]) -> dict[str, Any]:
    scores = score(result, doc)
    del scores["rows"]
    matched = score_defects(result, doc)
    return {
        **scores,
        "joins_confirmed": len(result.joins),
        "findings": len(result.defects),
        "exact": sum(row["reported_with_exact_count"] for row in matched),
        "defects": matched,
    }


def _outcome(
    question: questions.Question, draft: hybrid.Draft, catalog: Catalog, checker: Source
) -> dict[str, Any]:
    observed = score_draft(question, draft, catalog, checker)
    if observed["run_error"] or not observed["in_release_catalog"]:
        raise ValueError(f"{question.id}: failed draft, validation, plan or execution")
    return {
        "id": question.id,
        "engine": draft.engine,
        "figure": observed.get("figure"),
        "plan_validated": observed.get("plan_validated"),
        "missing": observed.get("missing", []),
        "correct": observed["correct"],
    }


def run(
    doc: dict[str, Any], port: int, event: hybrid.Event | None, *, frozen_joins: bool = False
) -> dict[str, Any]:
    started = time.monotonic()
    native, native_scope = _discovery("native", doc)
    vendor, vendor_scope = _discovery("nvidia", doc)
    selection = hybrid.resolve(vendor, native, truth.concept_specs(doc))
    chosen = selection.result

    # The release is only an input to drafting. Freeze all choices before asking for figures.
    catalog = truth.release_catalog(doc)
    a, b = _drafts("native", doc), _drafts("nvidia", doc)
    planned = questions.build(doc)
    decisions = {q.id: hybrid.choose(a[q.id], b[q.id], catalog) for q in planned}
    review = [q for q in planned if hybrid.event_review(q.text, decisions[q.id], b[q.id], catalog, event)]

    reader, checker = Source(port, "native"), Source(port, "t001_check")
    refs = common.scope_tables(reader)
    hybrid.validate_inventory(vendor, refs, vendor_scope, native_scope)
    tables = {t.ref: t for t in reader.tables(refs)}
    if not tables or set(tables) != set(refs):
        raise ValueError("incomplete Trino catalog")
    print(f"Profiling {len(tables)} tables", flush=True)
    profiles = {ref: reader.profile(table) for ref, table in tables.items()}
    snapshot = datetime.fromisoformat(doc["generator"]["as_of"])
    profile_calls = reader.calls
    # Each control still verifies its own scope, requests and findings. Reuse only
    # aggregate counts with the same reader and immutable source data.
    probes = FrozenProbes(reader, enabled=frozen_joins)
    usage: dict[str, dict[str, int]] = {}

    def verify(name: str, proposal: DiscoveryResult) -> DiscoveryResult:
        before, requests, reused = reader.calls, probes.requests, probes.reused
        result = hybrid.verify(proposal, probes, tables, profiles, snapshot)
        usage[name] = {
            "requests": probes.requests - requests,
            "reused": probes.reused - reused,
            "submitted": reader.calls - before,
        }
        return result

    verified = verify("hybrid", chosen)
    print(f"Rechecked {len(verified.joins)} hybrid joins", flush=True)
    control = verify("native", native)
    vendor_only = verify("nvidia", vendor)
    rows = [_outcome(q, decisions[q.id], catalog, checker) for q in planned]
    draft_calls = checker.calls
    alternatives = [_outcome(q, b[q.id], catalog, checker) for q in review]
    return {
        **common.run_info("hybrid-replay-frozen" if frozen_joins else "hybrid-replay"),
        "truth_data_sha256": doc["generator"]["data_sha256"],
        "seconds": round(time.monotonic() - started, 1),
        "catalogs": sorted({r.source for r in refs}),
        "tables": len(tables),
        "property_sources": dict(Counter(selection.sources.values())),
        "properties_for_review": [
            {"concept": name, "property": prop}
            for (name, prop), source in selection.sources.items()
            if source == "review"
        ],
        "changed_from_native": [
            {"concept": p.concept, "property": p.property}
            for p in chosen.properties
            if not any(
                (p.concept, p.property, p.table, p.column) == (n.concept, n.property, n.table, n.column)
                for n in native.properties
            )
        ],
        "join_probes": {"frozen": frozen_joins, "controls": usage},
        "statements": {
            "metadata_and_profiles": profile_calls,
            "hybrid_join_checks": usage["hybrid"]["submitted"],
            "native_control": usage["native"]["submitted"],
            "nvidia_control": usage["nvidia"]["submitted"],
            "hybrid_plans_and_reads": draft_calls,
            "event_plans_and_reads": checker.calls - draft_calls,
        },
        "hybrid": _summary(verified, doc),
        "native_verified": _summary(control, doc),
        "nvidia_verified": _summary(vendor_only, doc),
        "drafting": {
            "correct": sum(row["correct"] for row in rows),
            "questions": len(rows),
            "rows": rows,
        },
        "event_review": {
            "definition": event.definition if event else None,
            "alternatives": alternatives,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=18081)
    parser.add_argument("--truth-stdin", action="store_true")
    parser.add_argument(
        "--frozen-joins",
        action="store_true",
        help="reuse join counts across controls only when all synthetic sources stay fixed during this run",
    )
    parser.add_argument("--event", nargs=4, metavar=("CONCEPT", "EVENT", "VERB", "DEFINITION"))
    args = parser.parse_args()
    doc = read_object("reference", sys.stdin.read()) if args.truth_stdin else truth.load()
    result = run(
        doc, args.port, hybrid.Event(*args.event) if args.event else None, frozen_joins=args.frozen_joins
    )
    print(common.write_result(result["run"], result, partial=True))


if __name__ == "__main__":
    main()
