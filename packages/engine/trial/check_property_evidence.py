"""Print a read-only T-001 property comparison. No provider calls or changes to the archive."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from typing import Any

from ontaix_engine.discovery_scope import require_scope
from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.scope import DiscoveryScope
from ontaix_engine.native.inventory import read_tables
from trial import common, hybrid, run_hybrid, truth
from trial.evidence_json import read_object
from trial.property_evidence import Policy, resolve_with_evidence
from trial.score_discovery import score
from trial.trino_source import TrinoMetadataSource, validate_plan

# Exploratory storage hypotheses for this retrospective only. No physical
# names, observed values or expected locations enter the requirements.
ASSUMPTIONS: dict[hybrid.Label, str] = {
    ("Purchase order", "Net value"): "numeric",
    ("Purchase order line", "Quantity"): "numeric",
    ("Purchase order line", "Net price"): "numeric",
    ("Purchase order line", "Net value"): "numeric",
    ("Material", "Standard price"): "numeric",
    ("Inbound delivery", "Quantity"): "numeric",
    ("Goods receipt line", "Ordered quantity"): "numeric",
    ("Goods receipt line", "Delivered quantity"): "numeric",
    ("Goods receipt line", "Rejected quantity"): "numeric",
    ("Stock level", "Quantity"): "numeric",
    ("Stock level", "Minimum stock"): "numeric",
    ("Outbound delivery", "Quantity"): "numeric",
    ("Supplier contract", "Penalty rate per week"): "numeric",
    ("Supplier contract", "Penalty cap"): "numeric",
    ("Supplier contract", "Negotiated discount"): "numeric",
    ("Price list entry", "Unit price"): "numeric",
    ("Invoice", "Net amount"): "numeric",
    ("Invoice", "Tax amount"): "numeric",
    ("Invoice line", "Quantity"): "numeric",
    ("Invoice line", "Unit price"): "numeric",
    ("Invoice line", "Amount"): "numeric",
    ("Credit note", "Net amount"): "numeric",
    ("Budget", "Amount"): "numeric",
    ("Supplier", "Name"): "text",
    ("Supplier", "Country"): "text",
    ("Supplier contact", "Name"): "text",
    ("Supplier contact", "Email address"): "text",
    ("Supplier contact", "Phone number"): "text",
    ("Purchase order", "Currency"): "text",
    ("Buyer", "Name"): "text",
    ("Material", "Description"): "text",
    ("Plant", "Name"): "text",
    ("Plant", "Country"): "text",
    ("Warehouse", "Name"): "text",
    ("Credit note", "Reason"): "text",
    ("Cost centre", "Name"): "text",
    ("Supplier", "Certificate expiry"): "temporal",
    ("Purchase order", "Promised date"): "temporal",
    ("Purchase order", "Created on"): "temporal",
    ("Order confirmation", "Confirmed on"): "temporal",
    ("Order confirmation", "Confirmed delivery date"): "temporal",
    ("Inbound delivery", "Received date"): "temporal",
    ("Inbound delivery", "Announced on"): "temporal",
    ("Inbound delivery", "Shipped on"): "temporal",
    ("Goods receipt", "Received on"): "temporal",
    ("Stock level", "As of"): "temporal",
    ("Outbound delivery", "Shipped on"): "temporal",
    ("Supplier contract", "Valid from"): "temporal",
    ("Supplier contract", "Valid to"): "temporal",
    ("Invoice", "Invoice date"): "temporal",
    ("Invoice", "Due date"): "temporal",
    ("Credit note", "Date"): "temporal",
}


class Metadata(TrinoMetadataSource):
    reads = 0

    def query(self, sql: str) -> list[tuple]:
        if not sql.startswith("SELECT ") or validate_plan(super().query, sql) is not None:
            raise EngineUnavailableError("The trial could not validate the inventory read.")
        self.reads += 1
        return super().query(sql)


def run(doc: dict[str, Any], port: int) -> dict[str, Any]:
    try:
        return _compare(doc, port)
    except Exception:
        # Metadata, driver exceptions and validation errors can contain source values.
        raise EngineUnavailableError("Property comparison unavailable.") from None


def _compare(doc: dict[str, Any], port: int) -> dict[str, Any]:
    concepts = truth.concept_specs(doc)
    require_scope(DiscoveryScope(tables=(), concepts=concepts))
    requested = {(c.name, p) for c in concepts for p in c.properties}
    if not ASSUMPTIONS.keys() <= requested:
        raise ValueError("Missing trial properties.")
    vendor, nv_count = run_hybrid._discovery("nvidia", doc)
    native, native_count = run_hybrid._discovery("native", doc)
    reader = Metadata("127.0.0.1", port, "t001_check")
    scope = DiscoveryScope(tables=common.scope_tables(reader), concepts=concepts)
    require_scope(scope)
    hybrid.validate_inventory(vendor, scope.tables, nv_count, native_count)
    tables = read_tables(reader, scope.tables)
    trials = {
        "baseline": hybrid.resolve(vendor, native, scope.concepts),
        "parents": resolve_with_evidence(vendor, native, scope, tables, {}, policy="typed"),
    }
    policies: tuple[Policy, ...] = ("typed", "corroborated", "veto")
    for policy in policies:
        trials[policy] = resolve_with_evidence(vendor, native, scope, tables, ASSUMPTIONS, policy=policy)

    # Reference locations are used only after all selectors have finished.
    outcomes = {}
    for name, selection in trials.items():
        scores = score(selection.result, doc)
        outcomes[name] = {
            "sources": dict(Counter(selection.sources.values())),
            "properties": scores["properties"],
            "supported": scores["supported"]["properties"],
        }
    return {
        "tables": len(tables),
        "columns": sum(len(t.columns) for t in tables.values()),
        "validated_reads": reader.reads,
        "validation_statements": reader.reads,
        "assumed_families": dict(Counter(ASSUMPTIONS.values())),
        "comparisons": outcomes,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=18081)
    parser.add_argument("--truth-stdin", action="store_true")
    args = parser.parse_args()
    try:
        doc = read_object("reference", sys.stdin.read()) if args.truth_stdin else truth.load()
        report = run(doc, args.port)
    except Exception:
        raise SystemExit("Property comparison unavailable.") from None
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
