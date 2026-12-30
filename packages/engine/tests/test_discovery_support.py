"""Separate raw discovery proposals from supported locations and reject failed replays."""

from __future__ import annotations

import json
from itertools import product
from pathlib import Path
from typing import Any

import pytest

from ontaix_engine.models.candidates import (
    ConceptCandidate,
    DiscoveryResult,
    JoinCandidate,
    PropertyCandidate,
)
from ontaix_engine.models.catalog import TableRef
from trial import rescore
from trial.score_discovery import score

FORECAST = TableRef(source="erp", schema_name="logistics", table="forecast")
ZONE = TableRef(source="fin", schema_name="dbo", table="zone")
ARCHIVE = FORECAST.model_copy(update={"schema_name": "history"})
P = ConceptCandidate(concept="Forecast", table=FORECAST)
Q = ConceptCandidate(concept="Zone", table=ZONE)
AMOUNT = PropertyCandidate(concept="Forecast", property="Freight", table=FORECAST, column="freight")
EDGE = JoinCandidate(
    from_table=FORECAST, from_column="region", to_table=ZONE, to_column="id", confirmed_by_data=True
)
BACK = JoinCandidate(
    from_table=ZONE, from_column="id", to_table=FORECAST, to_column="region", confirmed_by_data=True
)
DOC: dict[str, Any] = {
    "generator": {"data_sha256": "a" * 64},
    "reference_model": {
        "concepts": [
            {
                "concept": "Forecast",
                "source": "erp",
                "table": "logistics.forecast",
                "properties": [{"property": "Freight", "column": "freight"}],
            },
            {"concept": "Zone", "source": "fin", "table": "dbo.zone", "properties": []},
        ],
        "relationships": [
            {"relationship": "Allocation", "column": "logistics.forecast.region", "refers_to": "dbo.zone.id"}
        ],
    },
}


def _runs() -> DiscoveryResult:
    return DiscoveryResult(engine="native", concepts=(P, Q), properties=(AMOUNT,), joins=(EDGE,))


@pytest.mark.parametrize("reverse", [False, True])
def test_location_support_is_independent_of_candidate_order(reverse: bool) -> None:
    wrong = P.model_copy(update={"table": ARCHIVE})
    alt = AMOUNT.model_copy(update={"column": "net"})
    denied = BACK.model_copy(update={"confirmed_by_data": False})
    # The two booleans are independent expected raw and supported location matches.
    parents = [
        ((), False, False),
        ((P,), True, True),
        ((P, P), True, True),
        ((wrong,), False, False),
        ((P, wrong), True, False),
        ((P, wrong.model_copy(update={"concept": "FORECAST "})), True, False),
    ]
    fields = [
        ((), False, False),
        ((AMOUNT,), True, True),
        ((AMOUNT, AMOUNT), True, True),
        ((alt,), False, False),
        ((alt, AMOUNT), True, False),
        ((alt.model_copy(update={"property": " Freight "}), AMOUNT), True, False),
    ]
    links = [
        ((), False, False),
        ((EDGE,), True, True),
        ((BACK,), True, True),
        ((denied,), True, False),
        ((denied, EDGE), True, False),
        ((EDGE, BACK), True, True),
        ((EDGE.model_copy(update={"to_column": "region"}),), False, False),
    ]
    step = -1 if reverse else 1
    for (ps, pc, pok), (fs, fc, fok), (js, jc, jok), other in product(parents, fields, links, [(), (Q,)]):
        result = DiscoveryResult(
            engine="test", concepts=(*ps, *other)[::step], properties=fs[::step], joins=js[::step]
        )
        scored = score(result, DOC)
        assert scored["concepts"]["found"] == pc + len(other)
        assert scored["properties"]["found"] == fc
        assert scored["relationships"]["found"] == jc
        supported = scored["supported"]
        assert supported["concepts"]["found"] == pok + len(other)
        assert supported["properties"]["found"] == int(pok and fok)
        assert supported["relationships"]["found"] == int(pok and jok and bool(other))


def test_a_nonexact_label_cannot_supply_a_missing_proposal() -> None:
    changed = AMOUNT.model_copy(update={"concept": "forecast"})
    scored = score(_runs().model_copy(update={"properties": (changed,)}), DOC)
    assert scored["supported"]["properties"] == {"found": 0, "planted": 1, "share": 0.0}
    assert scored["properties"]["found"] == 0


def _record() -> dict[str, Any]:
    return {
        "run": "discovery-native",
        "engine": "native",
        "truth_data_sha256": "a" * 64,
        "result": _runs().model_dump(mode="json"),
        "scope_tables": 2,
        "joins_proposed": 1,
        "new_concepts_proposed": 0,
    }


@pytest.mark.parametrize(
    "place,key,value",
    [
        ("", "failed", True),
        ("", "run_error", "private detail"),
        ("", "status", "interrupted"),
        ("", "answer", "private detail"),
        ("", "result", None),
        ("", "joins_proposed", True),
        ("", "new_concepts_proposed", 1),
        ("", "scope_tables", False),
        ("result", "errors", ["private detail"]),
        ("result", "success", False),
        ("concepts", "error", "private detail"),
        ("properties", "failed", True),
        ("properties", "column", ["private detail"]),
        ("table", "error", "private detail"),
        ("joins", "status", "failed"),
        ("joins", "confirmed_by_data", "true"),
        ("joins", "confirmed_by_data", 1),
    ],
)
def test_ambiguous_evidence_cannot_enter_either_replay(
    tmp_path: Path, place: str, key: str, value: Any
) -> None:
    record = _record()
    result = record["result"]
    targets = {
        "": record,
        "result": result,
        "table": result["concepts"][0]["table"],
        **{k: result[k][0] for k in ("concepts", "properties", "joins")},
    }
    targets[place][key] = value
    path = tmp_path / "run.json"
    original = json.dumps(record)
    path.write_text(original, encoding="utf-8")
    with pytest.raises(ValueError, match="invalid discovery evidence") as info:
        rescore.read_run("discovery-native", DOC, path=path)
    assert "private detail" not in str(info.value)
    assert path.read_text(encoding="utf-8") == original


def test_legacy_record_without_optional_counts_or_default_fields_survives(tmp_path: Path) -> None:
    record = _record()
    del record["scope_tables"], record["new_concepts_proposed"], record["result"]["properties"][0]["evidence"]
    path = tmp_path / "run.json"
    path.write_text(json.dumps(record), encoding="utf-8")
    assert rescore.read_run("discovery-native", DOC, path=path) == record


@pytest.mark.parametrize(
    "alt",
    [
        BACK.model_copy(update={"from_column": " ID "}),
        BACK.model_copy(update={"to_table": FORECAST.model_copy(update={"source": " ERP "})}),
        BACK.model_copy(update={"from_table": ZONE.model_copy(update={"table": "ZONE"})}),
    ],
)
def test_normalized_join_can_contest_but_cannot_supply_a_confirmation(alt: JoinCandidate) -> None:
    for links, expected in [
        ((alt,), 0),
        ((EDGE, alt), 1),
        ((EDGE, alt.model_copy(update={"confirmed_by_data": False})), 0),
    ]:
        result = _runs().model_copy(update={"joins": links})
        assert score(result, DOC)["supported"]["relationships"]["found"] == expected


@pytest.mark.parametrize("section", ["concepts", "properties", "joins", "new_concepts", "defects", "target"])
def test_declared_table_count_covers_every_endpoint(tmp_path: Path, section: str) -> None:
    record = _record()
    evidence = record["result"]
    table = ARCHIVE.model_dump(mode="json")
    if section == "new_concepts":
        evidence[section].append({"table": table, "name": "Past"})
        record["new_concepts_proposed"] = 1
    elif section in ("defects", "target"):
        defect: dict[str, Any] = {"table": table, "kind": "orphans", "column": "id", "count": 1}
        if section == "target":
            defect["table"] = ZONE.model_dump(mode="json")
            defect["target"] = {"table": table, "column": "code", "matched": 1, "missing_targets": 1}
        evidence["defects"].append(defect)
    else:
        evidence[section][0]["from_table" if section == "joins" else "table"] = table
    path = tmp_path / "run.json"
    for count in (0, 1, 2, 3, 5):
        record["scope_tables"] = count
        path.write_text(json.dumps(record), encoding="utf-8")
        if count < 3:
            with pytest.raises(ValueError, match="invalid discovery evidence"):
                rescore.read_run("discovery-native", DOC, path=path)
        else:
            assert rescore.read_run("discovery-native", DOC, path=path) == record
