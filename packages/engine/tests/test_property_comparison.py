"""Repeat the property comparison without a database, retrieval service or model.

Run 'python -m tests.test_property_comparison' for per-corpus counts. The selectors
receive only requested names and proposals. Correctness is evaluated afterwards.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from typing import Any

import pytest

from ontaix_engine.models.candidates import DiscoveryResult
from ontaix_engine.models.scope import ConceptSpec
from tests import discovery_challenges, discovery_holdout, discovery_replication
from trial import common, hybrid

type Case = tuple[str, DiscoveryResult, DiscoveryResult, dict[hybrid.Label, str]]
type Tallies = dict[str, Counter[str]]


def _archive() -> Iterator[Case]:
    engines = {}
    references = []
    fingerprints = set()
    for name in ("native", "nvidia"):
        run = f"discovery-{name}"
        data = json.loads((common.RESULTS / f"{run}.json").read_text(encoding="utf-8"))
        assert data["run"] == run and data["scope_tables"] == 147
        fingerprints.add(data["truth_data_sha256"])
        result = DiscoveryResult.model_validate(data["result"])
        assert result.engine == data["engine"] == ("native" if name == "native" else "nvidia-auto-ontology")
        engines[name] = result
        rows = data["scores"]["rows"]["properties"]
        reference = {(r["concept"], r["property"]): r["expected"] for r in rows}
        assert len(reference) == len(rows) == 77
        references.append(reference)
    assert references[0] == references[1] and len(fingerprints) == 1 and all(fingerprints)
    yield "archive", engines["nvidia"], engines["native"], references[0]


def _generated(cases: Iterable[Case]) -> Iterator[Case]:
    for name, vendor, native, expected in cases:
        # Both sets of proposals have the same supplied parent in this experiment.
        assert vendor.concepts == native.concepts
        parents = {c.concept: c.table.qualified for c in native.concepts}
        yield name, vendor, native, {k: f"{parents[k[0]]}.{column}" for k, column in expected.items()}


def _evaluate(result: DiscoveryResult, reference: dict[hybrid.Label, str]) -> Counter[str]:
    tables = {c.concept: c.table for c in result.concepts}
    assert len(tables) == len(result.concepts)
    proposed = {(p.concept, p.property): p for p in result.properties}
    assert len(proposed) == len(result.properties) and proposed.keys() <= reference.keys()
    counts = Counter({"correct": 0, "wrong": 0, "withheld": 0, "correct_parent_and_column": 0})
    for key, expected in reference.items():
        p = proposed.get(key)
        if p is None:
            counts["withheld"] += 1
        elif f"{p.table.qualified}.{p.column}" != expected:
            counts["wrong"] += 1
        else:
            counts["correct"] += 1
            if tables.get(p.concept) == p.table:
                counts["correct_parent_and_column"] += 1
    return counts


def measure(cases: Iterable[Case]) -> dict[str, Any]:
    names = set()
    metrics: Tallies = defaultdict(Counter)
    provenance: Counter[str] = Counter()
    for case, vendor, native, expected in cases:
        assert case not in names and expected
        names.add(case)
        labels: dict[str, list[str]] = defaultdict(list)
        for concept, prop in expected:
            labels[concept].append(prop)
        scope = tuple(ConceptSpec(name=c, properties=tuple(p)) for c, p in labels.items())
        original = hybrid.reconcile(vendor, native)
        names_trial = hybrid.resolve(vendor, native, scope, names_trial=True)
        revised = hybrid.resolve(vendor, native, scope)
        assert revised.sources.keys() == expected.keys()
        chosen = {(p.concept, p.property) for p in revised.result.properties}
        assert chosen == {k for k, v in revised.sources.items() if v != "review"}
        assert len({(p.concept, p.column.casefold()) for p in revised.result.properties}) == len(chosen)
        provenance.update(revised.sources.values())
        for name, result in (
            ("native", native),
            ("nvidia", vendor),
            ("original", original),
            ("names_trial", names_trial.result),
            ("revised", revised.result),
        ):
            metrics[name].update(_evaluate(result, expected))
    assert names
    return {
        "cases": len(names),
        "properties": provenance.total(),
        "origins": dict(provenance),
        "scores": dict(metrics),
    }


def comparison() -> dict[str, Any]:
    return {
        "archive": measure(_archive()),
        "holdout": measure(_generated(discovery_holdout.cases())),
        "challenges": measure(_generated(discovery_challenges.cases())),
        "replication": measure(_generated(discovery_replication.cases())),
    }


def test_all_reported_counts_match_an_independent_comparison() -> None:
    report = json.loads((common.RESULTS / "hybrid" / "property-checks.json").read_text(encoding="utf-8"))
    assert report == comparison()


def test_attribution_does_not_depend_on_the_score_sheet() -> None:
    cases = list(_generated(discovery_holdout.cases()))
    poisoned = [(label, v, n, dict.fromkeys(ref, "unrelated")) for label, v, n, ref in cases]
    measured, control = measure(cases), measure(poisoned)
    assert control["origins"] == measured["origins"]
    assert all(r["correct"] == 0 for r in control["scores"].values())


@pytest.mark.parametrize("defect", ["duplicate", "unrequested", "no-parent"])
def test_scoring_does_not_reward_an_unusable_binding(defect: str) -> None:
    _, _, result, reference = next(_generated(discovery_holdout.cases()))
    p = result.properties[0]
    if defect == "no-parent":
        counts = _evaluate(result.model_copy(update={"concepts": ()}), reference)
        assert counts["correct_parent_and_column"] == 0 and counts["correct"] == len(reference)
        return
    extra = p if defect == "duplicate" else p.model_copy(update={"property": "unrequested"})
    with pytest.raises(AssertionError):
        _evaluate(result.model_copy(update={"properties": (*result.properties, extra)}), reference)


if __name__ == "__main__":
    print(json.dumps(comparison(), indent=2))
