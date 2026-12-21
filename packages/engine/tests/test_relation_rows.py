"""Compositional scalar proposals, independently of any question bank or source rows."""

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.coverage import missing_dependency
from ontaix_engine.analytics.event_program import compile_program
from ontaix_engine.analytics.scoped_draft import Release
from trial.related_data import bind
from trial.relation_program import compile_bound
from trial.relation_rows import build
from trial.semantic_terms import terms

EVENTS = EventRelease(
    table="memory.ops.assays",
    revision="test",
    scope="approved",
    item="assay",
    entity="sample",
    fields=(
        "assay_id",
        "sample_id",
        "assay_date",
        "verdict_code",
        "vial_count",
        "testing_fee_cents",
        "lab_note",
        "bench_name",
        "review_required",
    ),
    states=(("Accepted", "Y"), ("Rejected", "N"), ("Pending", "P")),
    areas=("Oak", "Elm", "Yew"),
    permitted_areas=("Oak", "Elm"),
    flag="review required",
    definition="marker",
)
PAIRED = bind(
    EVENTS,
    "samples",
    ("sample_id", "receipt_date", "allowance_cents", "district"),
    ("North", "Coastal"),
    "test",
)
ACCEPTED = ["eq", "status", ["state", "Y"]]
OAK = ["eq", "area", ["place", "Oak"]]
NORTH = ["eq", "region", ["zone", "North"]]


def plan(question, report, release: Release = PAIRED):
    source = terms(question, release).replace("receipt dates", "@opened").replace("receipt date", "@opened")
    candidate = build(source, release, report)
    if candidate is not None:
        compile_program(candidate, release)
        assert missing_dependency(question, candidate, release) is None
    return candidate


def filters(candidate, expected):
    assert candidate
    (step,) = candidate["steps"]
    assert step[0] == "filter"
    if len(expected) == 1:
        assert step[1] == expected[0]
    else:
        assert step[1][0] == "and"
        assert sorted(step[1][1:], key=str) == sorted(expected, key=str)


@pytest.mark.parametrize(
    "question",
    [
        "Across North samples, what is the net testing fee in cents for accepted assays "
        "at Oak or Elm with at least 12 vials each and no review required? "
        "Include negative fees and return zero if none qualify.",
        "For accepted assays on North samples at either Oak or Elm, sum the signed testing fees "
        "where the vial count was no less than 12 and review required was false. Include credits.",
        "Sum testing fees for accepted assays of North samples at Oak or Elm with no review required "
        "and 12 or more vials per assay.",
    ],
)
def test_scope_and_sign_instructions_do_not_consume_a_predicate(question):
    candidate = plan(question, "cents")
    assert candidate is not None
    filters(
        candidate,
        [
            NORTH,
            ACCEPTED,
            ["or", OAK, ["eq", "area", ["place", "Elm"]]],
            ["ge", "units", 12],
            ["not", "flag"],
        ],
    )
    assert candidate["result"] == ["sum", "cents"]
    assert candidate["grain"] == "detail"


@pytest.mark.parametrize(
    ("phrase", "expected"),
    [
        ("a testing fee below -1,200 cents", ["lt", "cents", -1200]),
        ("a testing fee of at most 50 cents", ["le", "cents", 50]),
        ("more than 10 vials per assay", ["gt", "units", 10]),
        ("fewer than 3 vials", ["lt", "units", 3]),
        ("a non-negative testing fee", ["ge", "cents", 0]),
        ("a testing fee strictly greater than zero", ["gt", "cents", 0]),
        ("a zero testing fee", ["eq", "cents", 0]),
        ("a vial count of exactly 6", ["eq", "units", 6]),
    ],
)
def test_row_predicates_bind_their_own_measure(phrase, expected):
    candidate = plan(f"How many distinct samples had at least one accepted assay with {phrase}?", "entities")
    assert candidate is not None
    filters(candidate, [ACCEPTED, expected])
    assert candidate["result"] == ["distinct", "entity"]


def test_reversed_quantity_phrase_requires_the_released_qualifier():
    fields = (*EVENTS.fields[:4], "liquid_volume", *EVENTS.fields[5:])
    release = EventRelease.model_validate(dict(EVENTS.model_dump(), fields=fields))
    question = "What was the total volume of liquid for accepted assays with a positive testing fee?"
    candidate = plan(question, "units", release)
    assert candidate is not None
    filters(candidate, [ACCEPTED, ["gt", "cents", 0]])
    assert candidate["result"] == ["sum", "units"]
    assert not plan(question.replace("liquid", "water"), "units", release)


def test_repeated_amount_instruction_binds_to_the_same_measure_and_event():
    fields = (*EVENTS.fields[:4], "liquid_volume", *EVENTS.fields[5:])
    release = EventRelease.model_validate(dict(EVENTS.model_dump(), fields=fields))
    question = (
        "How much volume of liquid in total was treated in accepted runs at Oak "
        "that had review required and a positive testing fee? "
        "Count the volume on every qualifying assay and return zero if there were none."
    )
    candidate = plan(question, "units", release)
    assert candidate is not None
    filters(candidate, [ACCEPTED, OAK, "flag", ["gt", "cents", 0]])
    assert candidate["result"] == ["sum", "units"]
    for wrong in ("the testing fees", "the volume on every sample", "the maximum volume"):
        assert not plan(question.replace("the volume", wrong), "units", release)
    assert not plan(question.replace("qualifying assay", "qualified technician"), "units", release)


@pytest.mark.parametrize(
    ("condition", "expected"),
    [
        ("took at least 37 vials per assay", ["ge", "units", 37]),
        ("used 4 vials or fewer per assay", ["le", "units", 4]),
        ("recorded more than 6 vials per assay", ["gt", "units", 6]),
    ],
)
def test_only_explicit_event_thresholds_can_cross_the_parent_description(condition, expected):
    question = (
        f"Sum testing fees for accepted assays at Oak on North samples that {condition} "
        "and had no review required."
    )
    candidate = plan(question, "cents")
    assert candidate is not None
    filters(candidate, [ACCEPTED, OAK, NORTH, expected, ["not", "flag"]])
    assert candidate["grain"] == "detail"
    assert not plan(question.replace(" per assay", ""), "cents")
    assert not plan(question.replace("per assay", "per sample"), "cents")


@pytest.mark.parametrize(
    "question",
    [
        "Across the Oak and Elm benches, how many vials in total came from accepted or rejected assays "
        "with a negative testing fee? Exclude assays whose entire lab note was exactly HOLD, "
        "but keep assays with no note.",
        "How many vials did Oak and Elm log on accepted or rejected assays? "
        "Include only assays with negative testing fees and no review required. "
        "Keep assays without a lab note.",
        "What was the total vial count for accepted and rejected assays at Oak or Elm that carried "
        "a negative testing fee and had no review required? Include assays with null lab notes.",
    ],
)
def test_supplemental_row_conditions_and_null_conventions(question):
    candidate = plan(question, "units")
    assert candidate is not None
    filters(
        candidate,
        [
            ["or", ACCEPTED, ["eq", "status", ["state", "N"]]],
            ["or", OAK, ["eq", "area", ["place", "Elm"]]],
            ["lt", "cents", 0],
            ["not", "flag"],
        ],
    )
    assert candidate["result"] == ["sum", "units"]


def test_signed_total_and_missing_note_must_agree_with_the_verified_definition():
    question = (
        "Sum testing fees for accepted assays that each covered at least 17 vials and had "
        "no review required. "
        "Include credits and assays with no lab note."
    )
    for definition in ("line", "marker", "blank", "absent"):
        release = EventRelease.model_validate(dict(EVENTS.model_dump(), definition=definition))
        candidate = plan(question, "cents", release)
        if definition in {"line", "marker"}:
            filters(candidate, [ACCEPTED, ["ge", "units", 17], ["not", "flag"]])
        else:
            assert candidate is None


def test_secondary_constraints_do_not_change_the_grain():
    question = (
        "How many vials did Oak log on accepted assays for North samples? "
        "Include only assays that took place on or after the receipt date and carried a positive testing fee."
    )
    candidate = plan(question, "units")
    assert candidate is not None
    filters(candidate, [OAK, ACCEPTED, NORTH, ["ge", "day", "opened"], ["gt", "cents", 0]])
    assert candidate["grain"] == "detail"
    # The experimental compiler binds this leading restriction at parent grain.
    bounded = question.replace("samples?", "samples with a positive allowance?")
    source = terms(bounded, PAIRED).replace("receipt date", "@opened")
    extended = build(source, PAIRED, "units")
    assert extended is not None
    assert extended == dict(candidate, steps=[["filter", ["gt", "budget", 0]], *candidate["steps"]])
    compile_bound(extended, PAIRED)
    assert missing_dependency(bounded, extended, PAIRED) is None


def test_parent_threshold_and_day_filter_preserve_distinctness():
    question = (
        "How many distinct North samples with an allowance under 810 cents had an accepted assay "
        "after the receipt date? Count each sample once."
    )
    source = terms(question, PAIRED).replace("receipt date", "@opened")
    candidate = build(source, PAIRED, "entities")
    assert candidate and candidate["grain"] == "detail"
    assert candidate["result"] == ["distinct", "entity"]
    assert candidate["steps"][0] == ["filter", ["lt", "budget", 810]]
    filters(dict(steps=candidate["steps"][1:]), [NORTH, ACCEPTED, ["gt", "day", "opened"]])
    compile_bound(candidate, PAIRED)
    assert missing_dependency(question, candidate, PAIRED) is None


def test_declared_grain_and_notes_are_checked_against_the_main_predicate():
    q = "Count accepted assays with not less than 6 vials, exclude assays with review required."
    filters(plan(q, "rows"), [ACCEPTED, ["ge", "units", 6], ["not", "flag"]])
    assert not plan(q + " Count each sample once.", "rows")
    assert not plan(q + " Exclude assays with more than 5 vials.", "rows")
    assert not plan(q + " Include only assays at Oak or with more than 5 vials.", "rows")
    assert not plan(q + " Include only assays with review required.", "rows")


@pytest.mark.parametrize(
    "tail",
    [
        "Exclude assays whose lab note contains HOLD.",
        "Exclude assays with negative testing fees and review required.",
        "Exclude assays at Oak or with negative testing fees.",
        "Include only assays taken before the first rejection.",
        "Include only samples with no review required.",
        "Include only assays with two or more reviews.",
        "Include only assays with a positive allowance.",
        "Include only assays with a positive allowance per assay.",
        "Include only assays that each used at least 5 vials per sample.",
        "Include assays with no lab note and all rejected assays.",
        "Include credits and orphan assays.",
        "Count the testing fees on every qualifying assay.",
        "Exclude assays with review required. Keep assays with review required.",
    ],
)
def test_never_skip_an_unresolved_supplement(tail):
    assert not plan("Sum vials for accepted assays. " + tail, "units")


@pytest.mark.parametrize(
    ("definition", "condition", "expected"),
    [
        ("marker", "whose entire lab note was exactly HOLD", "flag"),
        ("marker", "whose lab note equals exactly HOLD", "flag"),
        ("marker", "where the lab note was not exactly HOLD", ["not", "flag"]),
        ("line", "with a full line exactly HOLD in the lab note", "flag"),
        ("line", "whose lab note had a full LF-delimited line exactly HOLD", "flag"),
        ("blank", "without a documented lab note", "flag"),
        ("blank", "with a documented lab note", ["not", "flag"]),
        ("blank", "where the lab note was null or blank", "flag"),
        ("absent", "with a missing lab note", "flag"),
        ("absent", "where the lab note was absent", "flag"),
        ("absent", "where the lab note was not missing", ["not", "flag"]),
        ("marker", "where the lab note was null", ["null", "note"]),
        ("blank", "where the lab note was not null", ["not", ["null", "note"]]),
        ("line", "without a review required", ["not", "flag"]),
    ],
)
def test_flag_definition_and_null_are_separate(definition, condition, expected):
    release = EventRelease.model_validate(dict(EVENTS.model_dump(), definition=definition))
    candidate = plan(f"How many assays {condition}?", "rows", release)
    assert candidate is not None
    filters(candidate, [expected])
    assert candidate["result"] == ["count"] and "grain" not in candidate


@pytest.mark.parametrize(
    ("question", "report", "result", "expected"),
    [
        ("How many calendar days had an accepted assay?", "days", ["distinct", "day"], ACCEPTED),
        ("How many different benches recorded accepted assays?", "areas", ["distinct", "area"], ACCEPTED),
        ("Among samples, how many had an assay at Oak?", "entities", ["distinct", "entity"], OAK),
        ("How many accepted were recorded?", "rows", ["count"], ACCEPTED),
        ("How many vials in total were used for accepted assays?", "units", ["sum", "units"], ACCEPTED),
        (
            "Count assays on their sample's receipt date.",
            "rows",
            ["count"],
            ["eq", ["days", "opened", "day"], 0],
        ),
        ("Sum vials for assays after the receipt date.", "units", ["sum", "units"], ["gt", "day", "opened"]),
    ],
)
def test_local_relations_and_requested_role(question, report, result, expected):
    candidate = plan(question, report)
    assert candidate is not None
    filters(candidate, [expected])
    assert candidate["grain"] == "detail"
    assert candidate["result"] == result


def test_opening_dates_and_budget_never_fan_out_to_detail_rows():
    dates = plan("How many distinct receipt dates were there for North samples?", "days")
    assert dates is not None
    filters(dates, [NORTH])
    assert dates["grain"] == "parent" and dates["result"] == ["distinct", "opened"]
    total = plan("Sum the allowances for North samples with at least one accepted assay.", "parent")
    assert total is not None
    filters(total, [NORTH, ["gt", "v0", 0]])
    assert total["grain"] == "parent" and total["result"] == ["sum", "budget"]
    assert total["before"] == [["filter", ACCEPTED]]
    assert total["rollup"] == {"v0": ["count"]}
    count = plan("How many North samples had an allowance over 400 cents?", "entities")
    assert count is not None
    filters(count, [NORTH, ["gt", "budget", 400]])
    assert count["grain"] == "parent"


@pytest.mark.parametrize(
    ("question", "report", "expected"),
    [
        (
            "What is the net testing fee for Oak and Elm assays combined where the status was accepted, "
            "at least 10 vials were used, and the entire lab note was exactly HOLD?",
            "cents",
            [["or", OAK, ["eq", "area", ["place", "Elm"]]], ACCEPTED, ["ge", "units", 10], "flag"],
        ),
        (
            "For all accepted assays, give me the sum of the signed testing fees. "
            "Include negative amounts as credits. If none qualify, return zero.",
            "cents",
            [ACCEPTED],
        ),
        ("Sum the negative testing fees for accepted assays.", "cents", [ACCEPTED, ["lt", "cents", 0]]),
        ("How many cents in total for accepted assays?", "cents", [ACCEPTED]),
        ("Sum of testing fees at the Oak bench.", "cents", [OAK]),
        ("How many assays were not accepted?", "rows", [["not", ACCEPTED]]),
        ("Count only assays from the North district.", "rows", [NORTH]),
        (
            "Count assays whose status was accepted and whose testing fee was non-zero.",
            "rows",
            [ACCEPTED, ["ne", "cents", 0]],
        ),
        ("Count accepted assays with review required set to true.", "rows", [ACCEPTED, "flag"]),
        ("How many assays at Oak or at Elm?", "rows", [["or", OAK, ["eq", "area", ["place", "Elm"]]]]),
        ("How many assays on or before their receipt date?", "rows", [["le", "day", "opened"]]),
        (
            "How many assays were logged on a sample's receipt date?",
            "rows",
            [["eq", ["days", "opened", "day"], 0]],
        ),
        (
            "How many assays where assay date was the receipt date?",
            "rows",
            [["eq", ["days", "opened", "day"], 0]],
        ),
        ("How many assays with 20 vials or fewer?", "rows", [["le", "units", 20]]),
        ("Count assays with a testing fee of 20 cents or higher.", "rows", [["ge", "cents", 20]]),
        ("Count accepted assays. If there are no qualifying assays, return zero.", "rows", [ACCEPTED]),
        ("How many recorded assays were at Oak?", "rows", [OAK]),
        ("How many assays were outside North?", "rows", [["not", NORTH]]),
        ("Sum all testing fees for accepted assays.", "cents", [ACCEPTED]),
        ("Sum vials for accepted assays only.", "units", [ACCEPTED]),
        ("Count assays whose verdict was accepted.", "rows", [ACCEPTED]),
        ("Among assays at Oak, how many did not have review required?", "rows", [OAK, ["not", "flag"]]),
        (
            "Among samples in North, how many also had an assay with a testing fee of at least 50 cents?",
            "entities",
            [NORTH, ["ge", "cents", 50]],
        ),
        (
            "How many samples had an accepted assay with 5 or more vials and a negative testing fee?",
            "entities",
            [ACCEPTED, ["ge", "units", 5], ["lt", "cents", 0]],
        ),
    ],
)
def test_local_variations(question, report, expected):
    filters(plan(question, report), expected)


@pytest.mark.parametrize(
    ("question", "report"),
    [
        ("How many assays for junior analysts at Oak?", "rows"),
        ("How many accepted assays with?", "rows"),
        ("How many assays with a positive testing fee and?", "rows"),
        ("How many assays and rejected samples?", "rows"),
        ("How many accepted samples?", "entities"),
        ("How many accepted samples had assays?", "entities"),
        ("How many samples were accepted and had assays?", "entities"),
        ("How many assays for accepted samples?", "rows"),
        ("How many assays for samples in North that had positive testing fees?", "rows"),
        ("How many assays for samples in North that had no review required?", "rows"),
        ("How many assays for samples with a positive allowance and negative testing fees?", "rows"),
        ("How many assays were treated?", "rows"),
        ("How many assays with 5 vials each, exclude samples with no assays?", "rows"),
        ("How many accepted benches had at least one assay?", "areas"),
        ("How many samples from Oak had an assay?", "entities"),
        ("How many samples on the receipt date had an assay?", "entities"),
        ("Sum the allowance for accepted samples with assays.", "parent"),
        ("How many samples with an accepted assay had at least five vials?", "entities"),
        ("How many samples with accepted assays had no review required?", "entities"),
        ("How many samples with accepted assays had a positive testing fee?", "entities"),
        ("How many samples with at least one assay had positive testing fees?", "entities"),
        ("How many samples had at least one assay and no review required?", "entities"),
        ("What is the total allowance for accepted assays?", "parent"),
        ("Sum testing fees of samples recorded in North with accepted assays.", "cents"),
        ("How many assays whose status was accepted or rejection was recorded?", "rows"),
        ("How many assays were outside accepted?", "rows"),
        ("How many samples with no accepted assay had at least one rejected assay?", "entities"),
        ("How many samples were outside North and Coastal?", "entities"),
        ("How many recorded assays were in North or at Oak?", "rows"),
        ("Sum the testing fees of accepted assays with no negative values.", "cents"),
        ("Sum the testing fees at Oak with a minimum 12 vials per sample.", "cents"),
        ("How many samples were accepted?", "entities"),
        ("How many samples had no review required accepted assays?", "entities"),
        ("Count samples without review required accepted assays.", "entities"),
        ("How many samples had an assay at Oak and a negative testing fee?", "entities"),
        ("Sum testing fees only for samples having at least one accepted assay.", "cents"),
        ("Sum testing fees for assays with positive testing fees. Include credits.", "cents"),
        ("How many assays with review required set to true and false?", "rows"),
        ("How many assays where the bench was North?", "rows"),
        ("How many assays with a charge for testing fees?", "rows"),
        ("How many assays in the district Oak?", "rows"),
        ("How many accepted assays were before a rejected assay?", "rows"),
        ("How many assays with more than 5 vials in total per sample?", "rows"),
        ("How many samples were not accepted?", "entities"),
        ("How many samples without an assay at Elm?", "entities"),
        ("How many samples at Oak and Elm had accepted assays?", "entities"),
        ("Count samples with no accepted assays and a positive testing fee.", "entities"),
        ("How many samples had at least one assay and a positive testing fee?", "entities"),
        ("How many samples had at least one accepted assay and a pending assay?", "entities"),
        ("How many assays were in the North district or at Oak?", "rows"),
        ("How many technicians recorded accepted assays?", "rows"),
        ("How many assays at Oak or with review required?", "rows"),
        ("How many assays were recorded at Yew?", "rows"),
        ("How many assays did not have a testing fee above 15 cents?", "rows"),
        ("How many assays with 5 cents per vial?", "rows"),
        ("How many assays after the first rejection?", "rows"),
        ("How many assays before the first accepted assay?", "rows"),
        ("How many assays with a lab note containing HOLD?", "rows"),
        ("How many assays with missing lab notes?", "rows"),
        ("How many assays had no review required and review required?", "rows"),
        ("How many samples had no review required assays?", "entities"),
        ("How many samples had only accepted assays?", "entities"),
        ("How many samples had either accepted assays or assays at Elm?", "entities"),
        ("How many samples had accepted assays at Oak and Elm?", "entities"),
        ("How many samples had accepted assays with more than 12 vials in total?", "entities"),
        ("How many samples had a testing fee over 10 cents?", "entities"),
        ("How many samples had an assay with 3 vials and an assay at Oak?", "entities"),
        ("How many samples had all their assays at Oak?", "entities"),
        ("How many accepted assays per sample?", "rows"),
        ("What is the net testing fee across samples with accepted assays?", "cents"),
        ("How many positive testing fees were recorded?", "cents"),
        ("Sum the testing fees and vials of accepted assays.", "cents"),
        ("Count assays at Oak. Count assays at Elm.", "rows"),
        ("Sum testing fees at Oak. Ignore negatives.", "cents"),
        ("Sum testing fees at Oak. Return 12 if none qualify.", "cents"),
        ("How many days elapsed since the receipt date?", "days"),
        ("How many samples and distinct benches?", "entities"),
        ("How many assays for each North sample?", "rows"),
        ("How many assays with a testing fee of at most 6 vials?", "rows"),
        ("How many assays at Oak with a fee raised by 10 cents?", "rows"),
        ("How many assays with a testing fee over 9223372036854775808?", "rows"),
    ],
)
def test_unresolved_scope_meaning_or_operators_are_never_dropped(question, report):
    assert plan(question, report) is None
