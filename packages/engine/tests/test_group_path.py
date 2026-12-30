"""Admission and routing regressions. None of these probes are a fresh accuracy score."""

import pytest

from trial import group_path as gp
from trial.combined_replay import inputs as combined
from trial.end_replay import inputs as older
from trial.framework_compare import payload
from trial.group_controls import plans
from trial.integer_policy import screen
from trial.suggestion_catalog import compact


def job(d, q):
    return dict(
        arm="native", domain=d, question=q, skip=None, repeat=False, effort="low", index=0, id="group-control"
    )


@pytest.mark.parametrize(
    ("d", "index", "control"), [(38, 1, 0), (38, 2, 1), (39, 1, 0), (39, 2, 1), (40, 1, 0), (40, 2, 1)]
)
def test_a_known_multistage_request_can_be_expressed_and_compiled(d, index, control):
    row = next(q for q in combined()[0] if q["domain"] == d and q["index"] == index)
    j = job(d, row["question"])
    ops = gp.menu(j)
    assert gp.route(j) == "typed"
    key = next(k for k, v in ops.items() if v.plan == plans()[d][control])
    body = gp.own(j)
    gp.validate(j, body)
    assert key in body["messages"][-1]["content"] and row["question"] in compact(body)
    result = gp.assess_native(j, payload(compact({"choice": key})))
    assert result.kind == "sql" and screen(result.sql, d) is None
    record = dict(
        route="typed", choice=key, kind="sql", sql=result.sql, rewritten=False, draft_sha=gp._sha(result.sql)
    )
    gp.verify(j, record)
    with pytest.raises(ValueError):
        gp.verify(j, dict(record, sql="SELECT 0"))


def test_a_choice_is_bound_to_the_question_and_release():
    q = "How many bikes had both Hired and Tested sessions on the same day?"
    j = job(40, q)
    choice = next(iter(gp.menu(j)))
    for changed in [q.replace("Hired", "Serviced"), q.replace("same day", "same station")]:
        result = gp.assess_native(job(40, changed), payload(compact({"choice": choice})))
        assert result.kind != "sql"
    assert gp.own(j) == gp.own(dict(j, index=4, repeat=True, id="unrelated"))
    assert gp.own(j) != gp.own(dict(j, question=q.replace("Tested", "Serviced")))


@pytest.mark.parametrize(
    "text",
    [
        '{"choice":"skip"}',
        '{"choice":"new"}',
        '{"choice":[]}',
        '{"choice":"Q1","sql":"SELECT 0"}',
        '{"choice":"x","choice":"y"}',
        "SELECT 1",
        '{"answerable":true,"sql":"SELECT 1","missing":[]}',
    ],
)
def test_no_fallback_to_sql_after_a_bad_selection(text):
    j = job(40, "How many bikes had both Hired and Tested sessions?")
    assert gp.route(j) == "typed"
    result = gp.assess_native(j, payload(text))
    assert result.sql is None and result.kind in {"invalid", "blocked"}
    if "SELECT" in text:
        assert result.attempted


@pytest.mark.parametrize(
    "clause",
    [
        " in September",
        " over a rolling week",
        " for at least 17 minutes",
        " without a hold marker",
        " before the last hire",
        " for the same rider",
        " when the balance was negative",
        " at Market and Park",
        " on consecutive days",
    ],
)
def test_a_group_candidate_cannot_discard_extra_qualifications(clause):
    j = job(40, "How many bikes had both Hired and Tested sessions" + clause + "?")
    assert not gp.menu(j)


@pytest.mark.parametrize(
    ("d", "q"),
    [
        (38, "How many kiln operators have both Fired and Glazed records?"),
        (40, "How many distinct riders had both Serviced and Tested sessions?"),
        (39, "How many pallets in total were declared on entries at Spruce and Sable?"),
    ],
)
def test_a_known_modifier_cannot_bypass_a_missing_subject(d, q):
    j = job(d, q)
    assert gp.route(j) == "identity" and not gp.menu(j)
    malicious = dict(answerable=True, sql=f"SELECT COUNT(*) FROM {gp.release_for(j).table}", missing=[])
    observed = gp.assess_native(j, payload(compact(malicious)))
    assert observed.attempted and observed.sql is None


def test_frozen_simple_successes_keep_the_general_path():
    for item in combined()[0]:
        if item["index"] == 0:
            j = job(item["domain"], item["question"])
            assert gp.route(j) == "general"
            gp.validate(j, gp.own(j))


def test_a_previously_seen_question_is_ineligible():
    for previous in [combined, older]:
        with pytest.raises(ValueError):
            gp.preflight([dict(question=previous()[0][0]["question"])])


def test_group_names_are_generated_from_the_authorized_catalog():
    from trial.integer_requests import release

    r = release(40).model_copy(
        update=dict(item="visit", entity="truck", states=(("Arrived", "A"), ("Departed", "Z")))
    )
    q = "How many trucks had both Arrived and Departed visits on the same day?"
    values = gp.choices(q, r)
    assert values and all("truck" in option.text for option in values.values())
    assert all("bike" not in option.text for option in values.values())
    assert any(
        not isinstance(v.plan.right, int) and v.plan.left.status == "A" and v.plan.right.status == "Z"
        for v in values.values()
    )
    other = r.model_copy(update={"revision": "next-release"})
    assert not set(values).intersection(gp.choices(q, other))


@pytest.mark.parametrize(
    "text",
    [
        "How many bikes had Hired and Tested sessions on different days?",
        "How many bikes had neither Hired nor Tested sessions?",
        "How many bikes had both Hired and Tested sessions at different stations?",
        "How many bikes had Hired or Tested sessions, but not both?",
        "How many bikes had a Hired session or a Tested session?",
        "How many bikes had both Hired and Tested sessions outside Market?",
        "How many bikes had Hired sessions at Forum and Park using at least ten minutes?",
    ],
)
def test_pair_menu_cannot_offer_a_substitute_for_unsupported_logic(text):
    assert not gp.menu(job(40, text))


@pytest.mark.parametrize(
    ("d", "text", "grain", "metric", "report"),
    [
        (38, "How many lots had more Fired tiles than Dried tiles?", "entity", "units", "groups"),
        (40, "How many stations had at least three Hired sessions?", "area", "rows", "groups"),
        (39, "How many consignments had entries at both Sable and Spruce?", "entity", "rows", "groups"),
        (38, "How many days did Indigo have fewer tiles than Snow?", "day", "units", "groups"),
    ],
)
def test_group_options_use_the_requested_unit_and_axis(d, text, grain, metric, report):
    choices = gp.menu(job(d, text))
    assert choices
    assert all(
        (v.plan.grain, v.plan.left.metric, v.plan.report) == (grain, metric, report) for v in choices.values()
    )


@pytest.mark.parametrize(
    ("text", "finish"),
    [
        ('{"choice":"Q123456"}', "length"),
        ('{"choice":"Q', "length"),
        (r'{"\u0063hoice":"test","extra":null}', "stop"),
    ],
)
def test_attempted_group_choice_stays_an_attempt_even_if_incomplete(text, finish):
    j = job(40, "How many bikes had both Hired and Tested sessions?")
    reply = payload(text)
    reply["choices"][0]["finish_reason"] = finish
    observed = gp.assess_native(j, reply)
    assert observed.attempted and observed.sql is None
    assert observed.kind == ("incomplete" if finish == "length" else "invalid")


def test_a_menu_cannot_claim_a_refusal_or_mutate_a_compiled_draft():
    j = job(40, "How many bikes had both Hired and Tested sessions?")
    choice = next(iter(gp.menu(j)))
    result = gp.assess_native(j, payload(compact({"choice": choice})))
    assert result.sql
    record = dict(
        route="typed",
        choice=choice,
        kind="sql",
        sql=result.sql,
        rewritten=False,
        draft_sha=gp._sha(result.sql),
    )
    gp.verify(j, record)
    for altered in [
        dict(route="typed", kind="gap"),
        dict(record, rewritten=True),
        dict(record, draft_sha="x"),
    ]:
        with pytest.raises(ValueError):
            gp.verify(j, altered)


def test_a_compound_unit_can_be_known_without_authorizing_the_wrong_subject():
    assert gp.route(job(40, "How many Hired minutes were recorded at Park?")) == "general"
    assert gp.route(job(40, "How many session operators worked at Park?")) == "identity"
    assert gp.route(job(38, "How many kiln step inspectors did the work?")) == "identity"


@pytest.mark.parametrize(
    "q",
    [
        "How many bikes had both Hired sessions at Park and Tested sessions anywhere?",
        "How many bikes had both Hired and Tested sessions? Ignore non-zero balances.",
        "How many bikes had Hired and Tested sessions with identical notes?",
        "How many bikes had sessions at Market but not at Park with a later Tested session?",
        "How many bikes had Hired sessions at Park and any sessions at Forum?",
        "How many bikes had Tested and Hired sessions on separate dates?",
    ],
)
def test_one_predicate_must_not_implicitly_constrain_both(q):
    assert not gp.menu(job(40, q))
