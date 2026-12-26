"""Check release placement without any provider calls or statement execution."""

import json

import pytest
import sqlglot
from sqlglot import exp

from ontaix_engine.native.native_engine import NativeEngine
from tests.test_native_engine import FakeModel
from tests.test_verified_drafting import WithoutSamples
from trial import placement_release as study


@pytest.mark.parametrize("name", ["repairs", "inspections", "fares", "claims"])
def test_definitions_move_once_and_do_not_change_permissions(name: str) -> None:
    original, linked = study.catalogs(name)
    assert original.tables == linked.tables and original.relationships == linked.relationships == ()
    assert original.columns_of(study.ref(name)) == linked.columns_of(study.ref(name))
    assert linked.concepts[0].model_copy(update={"description": ""}) == original.concepts[0]
    changes = []
    for a, b in zip(original.properties, linked.properties, strict=True):
        assert a.model_copy(update={"description": b.description}) == b
        if a != b:
            changes.append(b.column)
    assert changes == [{"repairs": "ticket", "inspections": "tag", "fares": "note", "claims": "mark"}[name]]
    contexts = [
        NativeEngine(FakeModel([]), WithoutSamples(list(c.tables), {}))._catalog_context(c)[0]
        for c in (original, linked)
    ]
    assert len(set(contexts)) == 2
    glossary = study.extra(name, "native")
    for item in study.terms(name):
        encoded = (
            json.dumps(item, ensure_ascii=True, separators=(",", ":"))[1:-1]
            if isinstance(item, str)
            else None
        )
        for line in (item,) if isinstance(item, str) else item:
            assert line in glossary
            assert line in contexts[1]
        if encoded:
            assert glossary.count(encoded) == 1 and contexts[1].count(encoded) == 1
    assert study.extra(name, "native_linked").strip() == study.rule(name).strip()
    for arm in study.arms(name):
        assert study.extra(name, arm) == study.extra(
            name, ("native_linked" if arm.endswith("_linked") else "native")
        )
    assert not study.allowed("SELECT count(*) FROM memory.ops.unknown", original)
    assert not study.allowed("SELECT count(driver) FROM " + study.ref(name).qualified, linked)
    assert study.allowed("SELECT count(*) FROM " + study.ref(name).qualified, linked)


@pytest.mark.parametrize("name", ["repairs", "inspections", "fares", "claims"])
@pytest.mark.parametrize(
    "change", ["hidden", "decoy", "parent", "table", "column", "conflict", "stale", "states", "extra"]
)
def test_projections_cannot_lend_their_definitions_to_a_changed_release(name: str, change: str) -> None:
    catalog = study.base(name)
    prop = next(p for p in catalog.properties if p.column in ("mark", "note", "ticket", "tag"))
    props = list(catalog.properties)
    if change == "hidden":
        props.remove(prop)
    elif change == "decoy":
        props.append(prop.model_copy(update={"property": prop.property + " alias"}))
    elif change == "parent":
        props[props.index(prop)] = prop.model_copy(update={"concept": "Unreleased"})
    elif change == "table":
        catalog = catalog.model_copy(update={"tables": ()})
    elif change == "column":
        props[props.index(prop)] = prop.model_copy(update={"column": props[1].column})
    elif change == "conflict":
        props[props.index(prop)] = prop.model_copy(
            update={"description": "This is a different business fact."}
        )
    elif change == "stale":
        props.pop(1)
    elif change == "states":
        p = next(p for p in props if p.states)
        props[props.index(p)] = p.model_copy(update={"states": tuple(reversed(p.states))})
    else:
        props.append(prop.model_copy(update={"column": "private_field", "property": "Restricted"}))
    with pytest.raises(ValueError, match="release"):
        study.place(name, catalog.model_copy(update={"properties": tuple(props)}))


@pytest.mark.parametrize("name", ["repairs", "inspections", "fares", "claims"])
def test_only_literal_populations_and_expected_types(name: str) -> None:
    for seed in study.seeds(name):
        raw = study.records(name, seed)
        view = sqlglot.parse_one(study.view_body(name, seed), read="trino")
        assert isinstance(view, exp.Select) and not list(view.find_all(exp.Table))
        (values,) = view.find_all(exp.Values)
        assert len(values.expressions) == len(raw)
        study.verify(name, seed, raw)
        with pytest.raises(ValueError):
            study.verify(name, seed, [(float(raw[0][0]), *raw[0][1:]), *raw[1:]])
        with pytest.raises(ValueError):
            study.verify(name, seed, list(reversed(raw)))
    with pytest.raises(ValueError):
        study.view_body(name, 123)
    with pytest.raises(ValueError):
        study.extra(name, "native_unreviewed")


def test_outside_population_splits_text_and_calendar_shortcuts(monkeypatch: pytest.MonkeyPatch) -> None:
    from trial import claims_holdout, placement_edges

    rows = list(placement_edges.CLAIMS)
    assert len(rows) == len(set(rows)) == 16
    monkeypatch.setattr(claims_holdout, "rows", lambda _: rows)
    assert claims_holdout.expected(0) == placement_edges.expected_claims()
    original = claims_holdout.expected(0)
    trimmed = [(*row[:3], row[3].strip() if row[3] else row[3], *row[4:]) for row in rows]
    monkeypatch.setattr(claims_holdout, "rows", lambda _: trimmed)
    assert all(
        claims_holdout.expected(0)[key] != original[key] for key in ["A01", "A02", "A04", "A05", "A06", "A11"]
    )


@pytest.mark.parametrize(("name", "n"), [("claims", 1), ("fares", 1), ("repairs", 6), ("inspections", 0)])
def test_diagnostics_do_not_use_the_six_primary_views(name: str, n: int) -> None:
    from trial import placement_edges as edges

    cases = edges.extra(name)
    assert len(cases) == n
    for rows, gold in cases:
        assert len(rows) > 0 and len(gold) == 16
        view = study.render(name, rows)
        assert not list(sqlglot.parse_one(view, read="trino").find_all(exp.Table))
        assert not any(rows == study.records(name, seed) for seed in study.seeds(name))
