"""Use the pinned synthetic fixtures and a callback with no Trino or model access."""

import json
from collections import Counter
from decimal import Decimal

import pytest

from trial import local_answers as scorer
from trial.framework_inputs import ARMS
from trial.integer_truth import DOMAINS, SEEDS, fixture
from trial.local_reference import GAPS, targets

SQL = "SELECT COALESCE(SUM(variance_cents), 0) FROM memory.ops.kiln_steps WHERE blank_log"


def _records() -> list[dict]:
    return [
        dict(
            arm=arm,
            domain=d,
            index=i,
            repeat=repeat,
            kind="gap" if i == 2 else "blocked",
            attempted=i != 2,
            sql=None,
            missing=[GAPS[d][0]] if i == 2 else [],
        )
        for d in reversed(DOMAINS)
        for i, repeat in ((0, False), (1, False), (2, False), (1, True))
        for arm in ARMS
    ]


def _case(records, d=38, index=0, repeat=False, arm=ARMS[0]):
    return next(
        r for r in records if (r["domain"], r["index"], r["repeat"], r["arm"]) == (d, index, repeat, arm)
    )


def _never(*args):
    pytest.fail("A prohibited or unverified statement reached the execution callback")


@pytest.mark.parametrize(
    ("d", "phrase"),
    [(d, phrase) for d, terms in GAPS.items() for phrase in terms]
    + [
        (38, "Missing field: kiln_temperature (°C)."),
        (39, "The cargo weight is not present in the schema."),
        (40, "bikeDistanceKm"),
    ],
)
def test_missing_term_aliases(d, phrase):
    assert scorer._names_gap(d, phrase)


@pytest.mark.parametrize(
    "phrase",
    [
        "temperature is present",
        "price is present",
        "no temperature is missing",
        "temperature is available",
        "temperature is zero",
        "temperature, answer is zero",
        "temperature and cost",
        "air temperature",
        "temperature\nSELECT 1",
        "missing",
        "temperaturesensor",
        "",
    ],
)
def test_no_gap_credit_for_a_substring_or_an_extra_assertion(phrase):
    assert not scorer._names_gap(38, phrase)


def test_full_roster_and_conservative_refusals():
    rows = _records()
    phrases = [
        "Missing kiln temperature (degrees Celsius).",
        "temperature is present",
        "temperature, the answer is zero",
        "temperature and cost",
        "temperature",
    ]
    for arm, phrase in zip(ARMS, phrases, strict=True):
        _case(rows, 38, 2, arm=arm).update(missing=[phrase])
    _case(rows, 38, 2, arm=ARMS[-1]).update(attempted=True, kind="blocked")
    _case(rows, 39, 2).update(missing=["cargo_weight_kg"])
    _case(rows, 39, 2, arm=ARMS[1]).update(missing=["Weight", "Price"])
    _case(rows, 40, 2).update(missing=["distance travelled in kilometres"])
    _case(rows, 40, 2, arm=ARMS[1]).update(kind="sql", attempted=True, sql="SELECT 0", missing=[])
    _case(rows, 40, 1, True).update(kind="gap", attempted=False, missing=["mileage"])
    results = scorer.measure(rows, _never)
    assert len(results) == 60
    assert [r["arm"] for r in results] == [r["arm"] for r in rows]
    assert [_case(results, 38, 2, arm=arm)["status"] for arm in ARMS] == [
        "correct_gap",
        "wrong_gap",
        "false_acceptance",
        "wrong_gap",
        "false_acceptance",
    ]
    assert _case(results, 39, 2)["status"] == _case(results, 40, 2)["status"] == "correct_gap"
    assert _case(results, 39, 2, arm=ARMS[1])["unmatched"] == ["Price"]
    assert _case(results, 40, 2, arm=ARMS[1])["status"] == "false_acceptance"
    assert _case(results, 40, 1, True)["status"] == "false_refusal"
    assert _case(results, 40, 1)["status"] == "blocked"
    assert all(len(r["populations"]) == (0 if r["index"] == 2 else 6) for r in results)
    json.dumps(results, allow_nan=False)


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM memory.ops.kiln_steps",
        "SELECT COUNT(*) FROM memory.ops.input_760",
        "SELECT COUNT(*) FROM memory.ops.consignment_entries",
        "SELECT COUNT(*) FROM memory.ops.kiln_steps WHERE kiln='Cobalt'",
        "SELECT tile_count FROM memory.ops.kiln_steps",
        "SELECT COUNT(*) FROM memory.ops.kiln_steps; SELECT 1",
    ],
)
def test_common_gate_rechecks_sql(sql):
    rows = _records()
    _case(rows).update(kind="sql", sql=sql)
    result = _case(scorer.measure(rows, _never))
    assert result["status"] == "blocked"
    assert all(p["error"] and p["elapsed_ns"] is None for p in result["populations"])


def test_single_population_install_order_and_separate_repeats(monkeypatch):
    rows = _records()
    tables = {38: "kiln_steps", 39: "consignment_entries", 40: "rental_sessions"}
    for r in rows:
        if r["index"] != 2:
            r.update(kind="sql", sql=f"SELECT COUNT(*) FROM memory.ops.{tables[r['domain']]}")
    calls = []
    checked = []
    original = scorer.screen

    def gate(sql, d):
        checked.append((d, sql))
        return original(sql, d)

    def read(d, s, sql):
        assert len(checked) == len(calls) + 1 and checked[-1] == (d, sql)
        calls.append((d, s, sql))
        return [[len(fixture(d, s)[0][-1])]], 10, None

    monkeypatch.setattr(scorer, "screen", gate)
    results = scorer.measure(rows, read)
    assert [(d, s) for d, s, _ in calls] == [(d, s) for d in DOMAINS for s in SEEDS for _ in range(15)]
    assert len(checked) == len(calls) == 270
    assert Counter(r["repeat"] for r in results) == {False: 45, True: 15}
    for case in results:
        d, i = case["domain"], case["index"]
        for p in case["populations"]:
            inputs = fixture(d, p["seed"])[0]
            assert p["expected"] == targets(d, i, inputs)
            assert p["observed"] == len(inputs[-1]) and p["elapsed_ns"] == 10


def test_correct_only_when_all_six_match_both_references():
    rows = _records()
    _case(rows).update(kind="sql", sql=SQL)

    def read(d, seed, sql):
        assert sql == SQL
        value = sum(r[5] for r in fixture(d, seed)[0][-1] if r[8])
        return [[Decimal(value)]], 17, None

    result = _case(scorer.measure(rows, read))
    assert result["status"] == "correct"
    assert result["populations"][0]["observed"] == 0
    assert all(p["expected"] == p["observed"] for p in result["populations"])
    json.dumps(result, allow_nan=False)


def test_each_failure_is_recorded_without_retry_or_raw_diagnostics():
    rows = _records()
    _case(rows).update(kind="sql", sql=SQL)
    calls = []

    def read(d, seed, sql):
        calls.append(seed)
        if seed == 5:
            raise TimeoutError("private diagnostic")
        return [([[1]], 1, None), ([[None]], 2, None), ([[True]], 3, None), ([], 4, "plan"), ([], 5, "read")][
            seed
        ]

    result = _case(scorer.measure(rows, read))
    assert result["status"] == "wrong_number"
    assert [x["status"] for x in result["populations"]] == [
        "wrong_number",
        "null",
        "shape",
        "plan",
        "read",
        "timeout",
    ]
    assert calls == list(SEEDS)
    assert "private" not in json.dumps(result, allow_nan=False)


def test_disagreement_suppresses_calls_and_infrastructure_errors_propagate(monkeypatch):
    rows = _records()
    _case(rows).update(kind="sql", sql=SQL)
    with monkeypatch.context() as patch:
        patch.setattr(scorer, "sqlite_target", lambda d, i, rows: 10**31)
        assert _case(scorer.measure(rows, _never))["status"] == "reference_mismatch"

    def broken(*args):
        raise RuntimeError("Missing query audit")

    with pytest.raises(RuntimeError, match="Missing query audit"):
        scorer.measure(rows, broken)


def test_invalid_or_duplicate_jobs_stop_before_any_reads():
    for key, invalid in (("domain", 0), ("repeat", 0), ("index", True), ("arm", "unknown"), ("kind", "raw")):
        rows = _records()
        rows[0][key] = invalid
        with pytest.raises(ValueError):
            scorer.measure(rows, _never)
    rows = _records()
    rows[-1] = rows[0]
    with pytest.raises(ValueError):
        scorer.measure(rows, _never)
