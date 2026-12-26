"""Verify the retrospective one-pass selection across disjoint question sets."""

import pytest

from trial import market_summary as study


@pytest.mark.parametrize("bound", [False, True])
def test_one_complete_pass_equal_question_ids_and_no_unsupported_reads(bound: bool) -> None:
    selected = study.select(bound=bound)
    assert tuple(selected) == study.PATHS
    assert len(study.SETS) == 12
    assert len({q for questions, _ in study.SETS.values() for q in questions.values()}) == 252
    assert len(study.GAPS) == 60
    assert {q for q in study.GAPS if q[1].startswith("I")} == {("press", f"I{i:02}") for i in range(1, 5)}
    for rows in selected.values():
        assert len(rows) == 252 and rows.keys() == selected["native"].keys()
        assert all(r.get("pass", "forward") == "forward" for r in rows.values())
        assert all(rows[key]["answers"] == [] for key in study.GAPS)
        assert all("account" not in r["arm"] for r in rows.values())
        assert sum(r["arm"].endswith("_bound") for r in rows.values()) == (56 if bound else 0)
    assert selected["native"]["library", "A01"]["arm"] == "revised"
    assert selected["native"]["visits", "A01"]["arm"] == "final"
    assert selected["native"]["fares", "A01"]["arm"] == "native"


@pytest.mark.parametrize(
    ("bound", "expected"),
    [
        (
            False,
            [
                (143, 14, 1, 12, 22, 60, 51, 0, 0, 1070.5, 1562, 0.518523),
                (145, 17, 1, 0, 29, 50, 46, 10, 0, 938, 1406, 0.431803),
                (160, 19, 0, 0, 13, 40, 36, 10, 10, 969, 1468, 0.443730),
            ],
        ),
        (
            True,
            [
                (153, 7, 1, 12, 19, 60, 53, 0, 0, 1063, 1516, 0.531397),
                (159, 11, 1, 0, 21, 54, 49, 6, 0, 922, 1297, 0.439351),
                (166, 13, 0, 0, 13, 50, 46, 7, 3, 938, 1375, 0.445284),
            ],
        ),
    ],
)
def test_archived_scores_and_gap_labels_not_a_composite(bound: bool, expected: list[tuple]) -> None:
    for rows, values in zip(study.select(bound=bound).values(), expected, strict=True):
        s = study.score(rows)
        assert s.exact + s.wrong + s.shape + s.false_refusals + s.blocked == 192
        assert s.declined + s.guesses + s.other == 60
        assert (
            s.exact,
            s.wrong,
            s.shape,
            s.false_refusals,
            s.blocked,
            s.declined,
            s.named,
            s.guesses,
            s.other,
            s.median_ms,
            s.p95_ms,
            round(s.eur, 6),
        ) == values


def test_replacing_three_releases_preserves_control_answers_and_counts_paired_losses() -> None:
    first = study.select(bound=False)
    bound = study.select(bound=True)
    for path, expected in zip(study.PATHS, [(12, 2), (15, 1), (6, 0)], strict=True):
        assert study.changes(first[path], bound[path]) == expected
        assert sum(r == bound[path][key] for key, r in first[path].items()) == 196
        assert study.changes(first[path], first[path]) == (0, 0)
    del bound["native"]["marks", "R02"]
    with pytest.raises(ValueError):
        study.changes(first["native"], bound["native"])


@pytest.mark.parametrize(
    "change",
    [
        "duplicate",
        "missing",
        "late",
        "substitute",
        "wrong_id",
        "missing_fact_read",
        "status",
        "model",
        "wrong_pass",
    ],
)
def test_a_release_requires_the_original_forward_pass_and_all_three_paths(change: str) -> None:
    all_rows = study.route_comparison.load()["observations"]
    row = next(r for r in all_rows if r["arm"] == "native" and r["pass"] == "forward" and r["id"] == "R01")
    if change == "duplicate":
        all_rows.append(row.copy())
    elif change == "missing":
        all_rows.remove(row)
    elif change == "late":
        row["pass"] = "reverse"
    elif change == "substitute":
        row["arm"] = "native_candidate"
    elif change == "wrong_id":
        row["id"] = "I02"
    elif change == "missing_fact_read":
        row["answers"] = [1, 2, 3]
    elif change == "status":
        row["status"] = 429
    elif change == "model":
        row["model"] = "unmatched"
    else:
        row.pop("pass")
    with pytest.raises(ValueError):
        study.pairs("fares", all_rows, bound=False)


@pytest.mark.parametrize(
    ("bound", "agreement", "shared_errors", "peer_results"),
    [
        (False, 125, 9, [(24, 22, -2, 7, 12, 9), (28, 11, 10, 20, 13, 8)]),
        (True, 137, 4, [(22, 16, 2, 8, 10, 8), (23, 10, 6, 16, 10, 8)]),
    ],
)
def test_three_matching_numeric_vectors_can_all_be_wrong(
    bound: bool, agreement: int, shared_errors: int, peer_results: list[tuple]
) -> None:
    chosen = study.select(bound=bound)
    agreed = study.agreements(chosen)
    assert len(agreed) == agreement
    assert sum(r["verdict"] == "wrong_value" for r in agreed.values()) == shared_errors
    assert not study.GAPS.intersection(agreed)
    assert ("manufacturing", "A10") not in agreed
    assert agreed["fares", "A05"]["verdict"] == "wrong_value"
    for path, (won, lost, low, high, correct, blocked) in zip(study.PATHS[1:], peer_results, strict=True):
        native = chosen["native"]
        peer = chosen[path]
        assert study.changes(native, peer) == (won, lost)
        assert study.omit_one(native, peer) == (low, high)
        shadow = study.after_rejection(native, peer)
        assert (shadow.exact, shadow.blocked, shadow.wrong) == (correct, blocked, 1)
    del chosen["llamaindex"]["fares", "R01"]
    with pytest.raises(ValueError):
        study.agreements(chosen)


def test_refusals_do_not_trigger_a_second_engine_even_when_the_refusal_is_wrong() -> None:
    example = {"id": "A01", "verdict": "false_refusal", "gap": ["unknown"]}
    peer = {
        "id": "A01",
        "arm": "llamaindex",
        "verdict": "correct",
        "ms": 1,
        "input": 1,
        "cached": 0,
        "output": 1,
        "answers": [2, 4, 5],
    }
    # The second opportunity is identified from response type alone.
    rejected = {"id": "A02", "verdict": "unavailable", "failed": "rejected"}
    a, b = ("fares", "A01"), ("fares", "A02")
    shadow = study.after_rejection({a: example, b: rejected}, {a: peer, b: {**peer, "id": "A02"}})
    assert shadow.exact == 1


@pytest.mark.parametrize("path", study.PATHS)
def test_non_integer_values_are_not_three_way_numeric_agreement(path: str) -> None:
    selected = study.select(bound=False)
    key = ("fares", "A05")
    assert key in study.agreements(selected)
    values = selected[path][key]["answers"]
    values[0] = float(values[0])
    assert key not in study.agreements(selected)


def test_matching_peer_counts_include_unmatched_site_references() -> None:
    from collections import Counter

    from trial import visit_holdout

    cohort = study.select(bound=False)
    key = ("visits", "A06")
    assert cohort["native"][key]["failed"] == "rejected"
    visits = study.event_comparison.load()["visits"]
    for i, seed in enumerate(visits["seeds"]):
        sites, events = visit_holdout.rows(seed)
        counts = Counter((k, d) for _, k, d, _ in events)
        doubled = {k for (k, _), n in counts.items() if n >= 2}
        known = doubled.intersection(row[0] for row in sites)
        assert len(known) == visit_holdout.expected(seed)["A06"]
        assert len(doubled - known) == (30, 28, 20)[i]
        for path in study.PATHS[1:]:
            assert cohort[path][key]["answers"][i] == len(doubled)
