"""Second QA pass on the actual route: case-blind scope and natural released totals.

No monkeypatch, model, database, case index or holdout text. Questions are
invented for QA over the synthetic release bindings.
"""

import pytest

from trial import compose_mentions, compose_path, compose_program, compose_scope, frame_path
from trial.framework_compare import payload
from trial.portable_fixtures import binding
from trial.suggestion_catalog import compact

TINTED = ["eq", "status", ["state", "T"]]
LICHEN = ["eq", "area", ["place", "Lichen"]]


def _label(r, unit: str) -> str:
    return next(k for k, v in frame_path.labels(r).items() if v == unit)


def _reply(r, unit: str, pick="none", **mentions) -> dict:
    choice: dict[str, object] = dict(result=_label(r, unit), per="none", total="none", pick=pick)
    if mentions:
        choice["mentions"] = mentions
    return payload(compact(dict(compose=choice)))


def _missing(name: str) -> dict:
    return payload(compact(dict(missing=name)))


def _admitted(q, reply, r) -> dict:
    found = compose_path.decide(q, reply, r)
    assert found.kind == "sql" and found.attempted and found.sql, found
    chosen = compose_path.program(q, reply, r)
    assert chosen is not None and chosen["mode"] == "compose"
    return chosen


# Scope regardless of case


@pytest.mark.parametrize(
    "d,q,name",
    [
        (51, "How many Tinted treatments happened at woad dye house?", "woad"),
        (52, "How many Started operations happened at gasket workshop?", "gasket"),
        (
            52,
            "How many maintenance operations at Spindle workshop were for work orders "
            "in foothills service region?",
            "foothills",
        ),
        (53, "How many Passed checks were recorded in the mesa network?", "mesa"),
        (53, "How many Passed checks were recorded in the network called mesa?", "mesa"),
        (53, "How many Passed checks were recorded in the network called Mesa?", "Mesa"),
    ],
)
def test_lowercase_unreleased_place_is_outside(d, q, name):
    r = binding(d)
    assert compose_scope.foreign_place(q, r) == name
    assert compose_path.route(q, r) == "outside"
    with pytest.raises(ValueError):
        compose_path.request(q, r)
    for reply in (_missing(name), _missing(""), _reply(r, "rows")):
        found = compose_path.decide(q, reply, r)
        assert found.kind == "blocked" and not found.attempted and found.sql is None and not found.missing


@pytest.mark.parametrize(
    "d,q",
    [
        (53, "How many Passed checks were recorded in each network?"),
        (53, "How many Passed checks were recorded in different networks?"),
        (52, "How many work orders had Completed operations at a single workshop?"),
        (52, "How many work orders had Completed operations at least two workshops?"),
        (52, "How many Completed operations happened at Spindle and Pulley workshops?"),
        (52, "How many Completed operations were for work orders in the service region?"),
        (51, "How many Tinted treatments were made at the dye house?"),
        (53, "How many Passed checks were recorded in the ridge network?"),
        (53, "How many Passed checks were recorded in the network called ridge?"),
        (52, "How many Completed operations were for work orders in the iron valley region?"),
        (51, "How many Tinted treatments were made at the lichen dye house?"),
    ],
)
def test_generic_and_released_places_remain_available(d, q):
    r = binding(d)
    assert compose_scope.foreign_place(q, r) is None
    assert compose_path.route(q, r) != "outside"


def test_lowercase_multiword_place_still_grounds():
    r = binding(52)
    q = "How many Completed operations were for work orders in the iron valley region?"
    g = compose_mentions.ground(q, r)
    assert [m.value for m in g.mentions if m.kind == "region"] == ["Iron Valley"]


# Natural released totals


def _prior(q, r, typed: dict, unit: str) -> None:
    """A checked frame plan keeps the frame route and its decision, unchanged."""
    selected = frame_path.candidate(q, r)
    assert selected is not None and selected["typed"] == typed and selected["report"] == unit
    assert compose_path.route(q, r) == "frame"
    reply = payload(compact(dict(report=_label(r, unit), roles=selected["roles"])))
    found = compose_path.decide(q, reply, r)
    assert found == frame_path.decide(q, reply, r)
    assert found.kind == "sql" and found.attempted and found.sql, found
    chosen = compose_path.program(q, reply, r)
    assert chosen is not None and chosen["mode"] == "frame" and chosen["typed"] == typed
    # A compose reply is off the frame wire.
    assert compose_path.decide(q, _reply(r, unit), r).sql is None


def _composed(q, r, typed: dict, unit: str, wrong: str, **roles) -> None:
    """The same wording also binds and assembles directly, with the measure locked."""
    g = compose_mentions.ground(q, r)
    slots = compose_program.menu(g, r)
    assert slots["result"] == [_label(r, unit)]
    choice: dict[str, object] = dict(result=_label(r, unit), per="none", total="none", pick="none")
    choice["mentions"] = roles
    assert compose_program.assemble(g, choice, r)["typed"] == typed
    with pytest.raises(ValueError):
        compose_program.assemble(g, dict(choice, result=_label(r, wrong)), r)


def test_fronted_status_and_place_with_a_locked_measure():
    r = binding(51)
    q = "For Tinted treatments at Lichen, what is the total dye cost?"
    typed = dict(steps=[["filter", ["and", TINTED, LICHEN]]], result=["sum", "cents"])
    _prior(q, r, typed, "cents")
    _composed(q, r, typed, "cents", "rows", m1="keep only", m2="keep only")


def test_fronted_unit_and_signed_total():
    r = binding(53)
    q = "In adjustment cents, what is the signed total for Drift checks at Ridge?"
    assert compose_path.route(q, r) == "compose"
    assert compose_program.menu(compose_mentions.ground(q, r), r)["result"] == [_label(r, "cents")]
    chosen = _admitted(q, _reply(r, "cents", m1="keep only", m2="keep only"), r)
    drift = ["eq", "status", ["state", "D"]]
    ridge = ["eq", "area", ["place", "Ridge"]]
    assert chosen["typed"] == dict(steps=[["filter", ["and", drift, ridge]]], result=["sum", "cents"])


def test_negative_amounts_keep_their_sign():
    r = binding(52)
    q = "What is the net charge of Completed operations with a negative charge?"
    completed = ["eq", "status", ["state", "C"]]
    typed = dict(
        steps=[["filter", ["and", completed, ["lt", "cents", 0]]]], result=["sum", "cents"], grain="detail"
    )
    _prior(q, r, typed, "cents")
    _composed(q, r, typed, "cents", "rows", m1="keep only", m2="event cents")


def test_plural_possessive_is_grounded():
    r = binding(51)
    g = compose_mentions.ground("What is the Tinted treatments' total dye cost at Lichen?", r)
    assert [(m.kind, m.value) for m in g.mentions] == [("state", "T"), ("area", "Lichen")]


# Earliest or latest day with every tie


def test_first_day_of_each_entity_with_all_ties():
    r = binding(51)
    q = "What is the total fabric metres on the first day of each fabric batch, including ties?"
    assert compose_path.route(q, r) == "compose"
    g = compose_mentions.ground(q, r)
    assert g.pick == "first" and g.pick_day and g.ties
    chosen = _admitted(q, _reply(r, "units", pick="first day"), r)
    assert chosen["typed"] == dict(
        steps=[["window", ["entity"], {"v0": ["min", "day"]}], ["filter", ["eq", "day", "v0"]]],
        result=["sum", "units"],
    )


def test_ranked_day_with_a_filter_is_ambiguous_and_refused():
    r = binding(51)
    q = "What is the total fabric metres of Tinted treatments on the first day of each fabric batch?"
    g = compose_mentions.ground(q, r)
    with pytest.raises(ValueError):
        compose_program.assemble(
            g,
            dict(
                result=_label(r, "units"),
                per="none",
                total="none",
                pick="first day",
                mentions=dict(m1="keep only"),
            ),
            r,
        )


@pytest.mark.parametrize(
    "q",
    [
        "What is the total fabric metres on the first day of each fabric batch, breaking ties by ID?",
        "What is the total fabric metres for each fabric batch, including ties?",
    ],
)
def test_tie_breakers_and_unattached_tie_clauses_fail_closed(q):
    with pytest.raises(ValueError):
        compose_program.menu(compose_mentions.ground(q, binding(51)), binding(51))


# Terminal instructions and glosses that restate released semantics


def _assembled(q, r, unit: str, pick="none", **roles) -> dict:
    choice: dict[str, object] = dict(result=_label(r, unit), per="none", total="none", pick=pick)
    if roles:
        choice["mentions"] = roles
    return compose_program.assemble(compose_mentions.ground(q, r), choice, r)["typed"]


def test_terminal_instruction_to_include_every_tie():
    r = binding(51)
    q = "What is the total fabric metres on the first day of each fabric batch? Include every tie."
    g = compose_mentions.ground(q, r)
    assert g.ties and g.pick_day
    assert _assembled(q, r, "units", pick="first day") == dict(
        steps=[["window", ["entity"], {"v0": ["min", "day"]}], ["filter", ["eq", "day", "v0"]]],
        result=["sum", "units"],
    )
    # Without a ranking there is nothing for the instruction to qualify.
    with pytest.raises(ValueError):
        compose_mentions.ground("What is the total fabric metres? Include every tie.", r)


def test_keep_negative_values_is_a_signed_sum_not_a_filter():
    r = binding(52)
    q = "What is the net charge of Completed operations? Keep negative values."
    g = compose_mentions.ground(q, r)
    assert g.signed and [m.kind for m in g.mentions] == ["state"]
    completed = ["eq", "status", ["state", "C"]]
    assert _assembled(q, r, "cents", m1="keep only") == dict(
        steps=[["filter", completed]], result=["sum", "cents"], grain="detail"
    )
    # "Keep only negative values" is a filter. It is not restated semantics and stays ungrounded.
    with pytest.raises(ValueError):
        compose_mentions.ground(
            "What is the net charge of Completed operations? Keep only negative values.", r
        )
    # A count has no sign to keep.
    with pytest.raises(ValueError):
        _assembled(
            "How many Completed operations were there? Keep negative values.", r, "rows", m1="keep only"
        )


def test_inverted_gloss_of_a_released_quantity():
    r = binding(52)
    q = "What is the total minutes of labour for Completed operations?"
    completed = ["eq", "status", ["state", "C"]]
    assert _assembled(q, r, "units", m1="keep only") == dict(
        steps=[["filter", completed]], result=["sum", "units"], grain="detail"
    )
    # Only the released field's own words can follow "of".
    with pytest.raises(ValueError):
        compose_mentions.ground("What is the total minutes of overtime for Completed operations?", r)


# Guards from earlier passes stay green


def test_survey_context_and_corrosion_cause_are_unchanged():
    r = binding(53)
    survey = "For our corrosion survey, how many distinct weather stations recorded Drift at Ridge?"
    found = compose_path.decide(survey, _missing("corrosion survey"), r)
    assert found.kind == "blocked" and not found.missing
    cause = "How many Drift checks at Ridge were caused by sensor corrosion?"
    found = compose_path.decide(cause, _missing("sensor corrosion"), r)
    assert found.kind == "gap" and found.missing == ("sensor corrosion",)
