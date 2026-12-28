"""Independent identity vetoes, release-specific labels and bounded operation choices."""

import pytest

from ontaix_engine.analytics import entity_terms as terms
from ontaix_engine.analytics.entity_measures import Measure, Suggestion, compile_suggestion
from trial.integer_policy import screen
from trial.integer_requests import binding, release


@pytest.mark.parametrize(
    ("domain", "question", "expected"),
    [
        (38, "How many distinct kiln operators did the work?", "kiln operators"),
        (38, "How many different kiln operators carried out Fired steps at Alto?", "kiln operators"),
        (40, "Count distinct station supervisors who logged sessions.", "station supervisors"),
        (40, "How many distinct riders hired a bike at Market?", "riders"),
        (39, "How many pallets in total were declared for consignments?", "pallets"),
        (39, "What is the total number of shipping containers in Delta?", "shipping containers"),
        (39, "How many different manifest entries were released?", None),
        (38, "How many tiles were recorded at Indigo?", None),
        (39, "How many distinct consignments had entries?", None),
        (40, "How many bikes have had sessions at two or more stations?", None),
        (40, "How many stations had no Hired sessions?", None),
        (39, "How many crates in total were recorded on Loaded entries?", None),
    ],
)
def test_known_modifier_is_not_proof_of_a_requested_identity_or_fact(domain, question, expected):
    assert terms.missing_subject(question, binding(domain)) == expected


def test_fresh_source_bindings_are_used_and_missing_units_block_generation():
    class Never:
        def complete_json(self, system, user):
            raise AssertionError("A missing measurement must not reach a model")

    r = release(38)
    fields = list(r.fields)
    fields[4] = "carton_count"
    fields[7] = "depot"
    custom = r.model_copy(update={"fields": tuple(fields), "item": "transfer", "entity": "truck"})
    assert terms.missing_subject("How many cartons were moved?", custom) is None
    for target in ["tiles", "packages", "depot managers", "truck owners"]:
        q = f"How many different {target} were recorded?"
        observed = terms.select(q, custom, Never())
        assert isinstance(observed, terms.MissingFact) and observed.subject == target


def test_response_schema_has_only_approved_keys_and_skip():
    permitted = terms.schema(binding(40))["properties"]["choice"]["enum"]
    assert "min:H" in permitted and "skip" in permitted and "after" not in permitted
    assert "max:F" not in permitted and "key" not in permitted
    assert "empty" in terms.schema(binding(39))["properties"]["choice"]["enum"]


@pytest.mark.parametrize(
    ("d", "choice", "question"),
    [
        (
            38,
            "max:F",
            "For each lot, select the firing step with the most tiles. Use earliest day then "
            "smallest step ID for ties. Sum the signed variance in cents.",
        ),
        (
            40,
            "min:S",
            "Sum the balances in cents for each bike's shortest service session. For ties use "
            "the earlier day and then the lower session ID. Keep negative balances negative.",
        ),
        (
            40,
            "max:T",
            "Sum the balance in cents for the longest Tested session per bike. Tie order is "
            "earliest day then smallest ID. Include positive and negative amounts.",
        ),
        (
            39,
            "before",
            "How many consignments had a hold line before the booking day? Count each consignment once.",
        ),
    ],
)
def test_reviewed_inflections_do_not_change_quantity_or_rank(d, choice, question):
    class Fixed:
        def complete_json(self, system, user):
            return {"choice": choice}

    r = binding(d)
    picked = terms.select(question, r, Fixed())
    assert isinstance(picked, Suggestion)
    assert screen(compile_suggestion(picked, question, r), d) is None
    for new in [" Only positive quantities.", " Exclude zero quantities.", " Without a hold line."]:
        assert not isinstance(terms.select(question + new, r, Fixed()), Suggestion)


def test_closed_choices_do_not_confer_new_meanings():
    class Previous:
        def complete_json(self, system, user):
            return {"choice": "max:H"}

    r = binding(40)
    q = "Sum balances in cents on each bike's longest Hired session. Earliest day then smallest ID wins."
    selected = terms.select(q, r, Previous())
    assert isinstance(selected, Suggestion) and selected.plan == Measure(op="max", code="H")
    for changed in [
        q.replace("bike", "rider"),
        q.replace("longest", "shortest"),
        q.replace("Hired", "Tested"),
        q.replace("Earliest", "Latest"),
        q + " Only in Park.",
        q + " Ignore negative balances.",
        q + " Only sessions with positive durations.",
        q + " Only sessions longer than 15 minutes.",
    ]:
        assert not isinstance(terms.select(changed, r, Previous()), Suggestion)


def test_prior_availability_controls_and_conditional_units_stay_separate():
    from trial.combined_replay import inputs as second
    from trial.end_replay import inputs as first

    for dataset in (first, second):
        bank, _ = dataset()
        for row in bank:
            if row["index"] != 4:
                assert terms.missing_subject(row["question"], binding(row["domain"])) is None


def test_replayed_valid_keys_survive_ordinary_restatement_of_signs_and_ties():
    from trial.selector_diagnostic import audit_selections, jobs

    count = 0
    for j, r in zip(jobs(), audit_selections(), strict=True):
        if r["model_choice"] is None:
            continue

        class Recorded:
            def complete_json(self, system, user, row=r):
                return {"choice": row["model_choice"]}

        b = binding(j["domain"])
        result = terms.select(j["question"], b, Recorded())
        assert isinstance(result, Suggestion)
        assert result.plan == terms.em.options(b)[j["expected"]][0]
        count += 1
    assert count == 5


@pytest.mark.parametrize(
    ("d", "op", "q"),
    [
        (40, "places", "How many bikes have never had sessions at two or more stations?"),
        (40, "places", "How many bikes had sessions at two or more stations on the same day?"),
        (
            39,
            "before",
            "How many consignments had at least two manifest entries with a hold line before booking day?",
        ),
        (38, "peak", "What was the highest daily amount of fuel in units for any one kiln?"),
    ],
)
def test_unstated_count_thresholds_or_unbound_measures_are_never_silently_substituted(d, op, q):
    class Fixed:
        def complete_json(self, system, user):
            return {"choice": op}

    assert not isinstance(terms.select(q, binding(d), Fixed()), Suggestion)


def test_wrong_rank_subject_tie_key_or_cost_is_not_a_supported_choice():
    class Fixed:
        def complete_json(self, system, user):
            return {"choice": "max:H"}

    base = "Sum balances in cents on each bike's longest Hired session. Earliest day then smallest ID wins."
    q = [base.replace("Hired session", w) for w in ("session that was not Hired", "non-Hired session")]
    q += [
        base.replace("bike's", "bike rider's"),
        base.replace("smallest ID", "smallest rider ID"),
        base.replace("Sum balances", "Sum fuel costs"),
    ]
    q += [
        base + " " + clause
        for clause in (
            "Only sessions lasting at least 15 minutes.",
            "Only sessions with a hold marker.",
            "Disregard sessions lasting zero minutes.",
        )
    ]
    for changed in q:
        assert not isinstance(terms.select(changed, binding(40), Fixed()), Suggestion)
