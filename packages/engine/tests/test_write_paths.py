"""Frozen discovery study on independent producer descriptions."""

from __future__ import annotations

import pytest

from trial import write_paths as paths
from trial.suggestion_catalog import ARMS, compact, digest


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ("entry", "entry", "entry"),
        ("system", "feed", "conflict"),
        ("transform", "replica", "conflict"),
        ("entry", None, "unknown"),
        (None, None, "unknown"),
        ("unclear", "unclear", "unknown"),
        ("feed", "unclear", "unknown"),
    ],
)
def test_one_source_never_suffices(a, b, expected) -> None:
    assert paths.consensus(a, b) == paths.consensus(b, a) == expected


@pytest.mark.parametrize("value", ["entry|replica", "Entry", "", True, "unknown", "conflict"])
def test_reject_arbitrary_declarations_instead_of_prompting_them(value) -> None:
    with pytest.raises(ValueError):
        paths.consensus("entry", value)


def test_tiers_preserve_every_location_and_stable_order() -> None:
    flags = ["system", "replica", "feed", "conflict", "unknown", "entry", "entry", "transform", "feed"]
    assert paths.tiers(flags) == [5, 6, 2, 8, 3, 4, 0, 1, 7]


def test_frozen_inputs_and_reversed_schedule() -> None:
    scopes = paths.measure()
    jobs = paths.schedule(scopes)
    assert len(jobs) == 72 and sum(s.sql_count for s in scopes.values()) == 384
    for i, job in enumerate(jobs[:36]):
        other = jobs[-1 - i]
        assert not job["reverse"] and other["reverse"]
        assert job["documents"] == other["documents"][::-1]
        assert (job["domain"], job["arm"], job["history"]) == (
            other["domain"],
            other["arm"],
            other["history"],
        )
    for start in range(0, 72, 6):
        group = jobs[start : start + 6]
        for flag in (True, False):
            arms = [j for j in group if j["history"] == flag]
            assert {j["arm"] for j in arms} == set(ARMS)
            assert len({digest(compact(j["documents"])) for j in arms}) == 1
        for a, b in zip(group[::2], group[1::2], strict=True):
            plain, extra = sorted([a, b], key=lambda j: j["history"])
            assert plain["arm"] == extra["arm"]
            assert len(plain["documents"]) == len(extra["documents"]) == 16
            for line, extended in zip(plain["documents"], extra["documents"], strict=True):
                assert extended.startswith(line + " | write path ")
                assert extended.split(" | write path ")[1] in paths.TIERS


@pytest.mark.parametrize(
    ("name", "kind"),
    [("item_id", "INTEGER"), ("amount_cents", "INTEGER"), ("opened_at", "DATE"), ("status", "TEXT")],
)
def test_formula_separates_holes_wraparound_and_second_cycle(name: str, kind: str) -> None:
    from trial import suggestion_catalog as catalog

    for pos in (1, 2, 5):
        for n in (
            0,
            1,
            16,
            17,
            18,
            21,
            22,
            23,
            24,
            52,
            53,
            54,
            78,
            105,
            106,
            307,
            308,
            309,
            400,
            615,
            616,
            617,
            9000,
        ):
            values = [catalog._value(name, "id", i, pos) for i in range(1, n + 1)]
            present = [v for v in values if v is not None]
            assert paths.expectation(n, "id", name, pos) == (kind, len(present), len(set(present)))


def test_missingness_and_conflicts_derive_only_from_table_identity() -> None:
    import hashlib

    original = {(d, t): (a, b) for d, t, a, b in paths.verified("readers.json", paths.READERS)}
    flags = paths.evidence()
    assert len(flags) == 96
    for domain in {d for d, t in original}:
        tables = [k for k in original if k[0] == domain]
        tables.sort(key=lambda k: hashlib.sha256(("/".join(("write-01", *k))).encode("ascii")).digest())
        for pos, k in enumerate(tables):
            a, b = original[k]
            if pos < 4 or a == "unclear":
                expected = "unknown"
            elif pos < 6:
                expected = "conflict"
            elif b == "unclear":
                expected = "unknown"
            elif a == b:
                expected = a
            else:
                expected = "conflict"
            assert flags[k] == expected


def test_inconsistent_profile_cannot_change_comparison(monkeypatch) -> None:
    from ontaix_engine.engine import EngineUnavailableError
    from trial import suggestion_catalog as catalog

    profile = catalog._Inventory.profile

    def changed(self, table):
        value = profile(self, table)
        first = value.columns[0].model_copy(update={"filled": value.columns[0].filled + 1})
        altered = value.model_copy(update={"columns": (first, *value.columns[1:])})
        self.measured[table.ref] = altered
        return altered

    monkeypatch.setattr(catalog._Inventory, "profile", changed)
    with pytest.raises(EngineUnavailableError, match="incomplete or inconsistent"):
        paths.measure()

    def plausible(self, table):
        value = profile(self, table)
        if value.rows > 60:
            col = value.columns[1]
            altered = col.model_copy(update={"distinct": col.distinct - 1})
            value = value.model_copy(update={"columns": (value.columns[0], altered, *value.columns[2:])})
            self.measured[table.ref] = value
        return value

    monkeypatch.setattr(catalog._Inventory, "profile", plausible)
    with pytest.raises(ValueError, match="Inconsistent discovery trial evidence"):
        paths.measure()


def test_first_six_recomputed_without_the_study_scorer() -> None:
    from trial import write_path_score as study

    events = study.load_calls()
    schemas = paths.verified("catalogs.json", paths.SCHEMAS)
    reports = study.compare()
    for source, truth in zip(("authors", "blind"), study.labels(), strict=True):
        report = reports[source]
        for flag in (False, True):
            for arm in ARMS:
                hits = set()
                wrong = set()
                slots = 0
                for a, b in zip(events[12::2], events[13::2], strict=True):
                    if a["history"] != flag or a["arm"] != arm:
                        continue
                    tables = sorted(
                        [(d, t) for d, t, *_ in schemas if d == a["domain"]], reverse=a["reverse"]
                    )
                    assert a["index"] == b["index"]
                    for pos in b["ids"][:6]:
                        slots += 1
                        bucket = hits if truth[tables[pos]] else wrong
                        bucket.add((a["reverse"], *tables[pos]))
                values = report["paths" if flag else "schema"][arm]
                assert len(wrong) == values["incorrect"] and 72 - slots == values["vacant"]
                assert len(hits) == values["sensitivity"][6]
                assert len({(d, t) for _, d, t in hits}) == values["distinct_hits"]
                assert values["missed"] == 2 * sum(truth.values()) - len(hits)


def test_modified_timings_ids_or_condition_do_not_replay() -> None:
    from trial import write_path_score as study

    scopes = paths.measure()
    primary, _ = study.labels()
    for i, field, value in [
        (12, "prompt_sha256", "0" * 64),
        (13, "ids", [1, 1]),
        (13, "ns", -1),
        (13, "input", 12001),
        (12, "history", None),
        (0, "sql", 31),
    ]:
        events = study.load_calls()
        events[i][field] = value
        with pytest.raises(ValueError):
            study.audit(scopes, events, primary)


def test_net_gains_do_not_erase_false_positives() -> None:
    from trial import write_path_score as study

    outcomes = study.compare()
    expected = {
        "native": (37, 64, 3),
        "candidate": (55, 66, 2),
        "langchain": (50, 61, 6),
        "llamaindex": (53, 63, 4),
    }
    for arm, (a, b, errors) in expected.items():
        assert not outcomes["advance"][arm]
        for reference in ("authors", "blind"):
            report = outcomes[reference]
            delta = report["comparison"][arm]
            assert delta["added_wrong"] == errors and not delta["checks"]["incorrect"]
            assert delta["gained"] - delta["lost"] == b - a
            for key, score in (("schema", a), ("paths", b)):
                data = report[key][arm]
                assert data["sensitivity"][6] == score and data["incorrect"] == 72 - score
                assert data["vacant"] == data["failed"] == 0
    before, after = study.audit(paths.measure(), study.load_calls(), study.labels()[0])

    def wrong(rows):
        return {(r.domain, r.reverse, t) for r in rows if r.arm == "candidate" for t in r.wrong}

    assert wrong(after) - wrong(before) == {
        ("bakery", True, "delivery_orders"),
        ("foundry", False, "coupon_receipts"),
    }


def test_all_equally_ranked_unknown_or_conflicting_groups() -> None:
    from trial.write_path_stress import all_masks

    outcomes = all_masks()
    assert len(outcomes) == 6 and all(x["masks"] == 8008 for x in outcomes)
    assert sum(x["hits"] for x in outcomes) == 522821
    assert sum(x["no_new"] for x in outcomes) == 32411
    assert sum(x["minimum"] for x in outcomes) == 52
    assert sum(x["maximum"] for x in outcomes) == 72
    assert sum(x["both_orders"] for x in outcomes) == 47332
