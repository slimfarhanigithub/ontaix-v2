"""The missing facts the candidate path offers: only phrases that can name a fact of a business.

The candidate path inherits a missing branch from the strict reader and from the span path. Both
name runs of unread words, and on questions the data can answer some of those runs name no fact:
an adjective ("real", "thin"), an idiom ("side by side"), a superlative of a held quantity
("longest run"), a quantifier before a held noun ("several bleachings"), a word the question
defines in terms the release holds. Measured with one live call per question, a small model named
such a phrase on seven of twelve answerable questions, and the product said that a fact was
missing. `span_evidence_missing` keeps only the phrases that can name a fact; where none is left
and no calculation is offered, the request offers the skip alone, and `decide` refuses a reply
that names a phrase the request does not offer. The strict path keeps its own missing branch.

Set L holds the seven answerable questions of that run and its three absent-fact questions, word
for word. Set M holds thirty-six questions by three authors who saw only the plain facts of the
textile, maintenance and weather fixtures: twelve each, four per fixture, half answerable
calculations worded with defined terms, idioms, loose adjectives, manner phrases and quantifiers,
half asking casually for a fact the data does not hold. The phrases offered for each question are
recorded; no calculation of either set is offered a missing fact.
"""

from __future__ import annotations

import pytest

from tests.test_span_evidence_breadth import RELEASES
from trial import span_evidence_choice_path, span_evidence_missing, span_evidence_path
from trial.framework_compare import payload
from trial.suggestion_catalog import compact

SET_L: tuple[tuple[str, str, str, str], ...] = (
    (
        "L51-1",
        "textile",
        "calc",
        "What's the longest run of fabric, in metres, that Madder scoured in a single "
        "treatment costing less than 10,000 cents? A treatment of exactly 10,000 cents is "
        "out. Take metres as written, corrections included, and answer 0 if no treatment "
        "qualifies.",
    ),
    (
        "L51-2",
        "textile",
        "calc",
        "Put the four dye houses side by side on metres of fabric fixed: how many metres "
        "separate the house that fixed the most from the house that fixed the least? Net "
        "corrections into each house's total, and a house that fixed nothing counts as 0 "
        "metres.",
    ),
    (
        "L51-3",
        "textile",
        "calc",
        "On how many different weekend days between 1 April and 30 June 2026, both included, "
        "did Amber do at least one bleaching? A day with several bleachings counts once.",
    ),
    (
        "L52-1",
        "maintenance",
        "calc",
        "Compare the Basin and Orchard regions on undocumented operations. Count the "
        "operations that have no real note, on work orders of each region, whatever their "
        "status or workshop. Give me the Basin count minus the Orchard count, as a negative "
        "number if Orchard has more.",
    ),
    (
        "L52-2",
        "maintenance",
        "calc",
        "First find the service region whose work orders carry the largest total authorised "
        "amount, counting each work order once whatever its number of operations, including "
        "work orders with no operation, and counting negative corrections as written. If two "
        "regions tie, take the one that comes first alphabetically. Then, for that region "
        "only, tell me how many operations are in the Started status and have no real note.",
    ),
    (
        "L53-1",
        "weather",
        "calc",
        "On how many different days did Ridge log a thin Power fault check, meaning a Power "
        "fault check with fewer than 15 readings? Exactly 15 readings is not thin; a negative"
        " reading count is. A day with several thin checks still counts once, and if there is"
        " no such check the answer is 0.",
    ),
    (
        "L53-2",
        "weather",
        "calc",
        "Which Prairie station keeps dragging us back out, and how badly? For every station, "
        "count the different days on which it had at least one Prairie check that did not end"
        " as Passed; two failed checks on one day are one day. I don't need the station "
        "itself, only the figure of the worst one: the highest number of such days that any "
        "single station reaches. If several stations share the top figure it is still that "
        "figure, and if Prairie has no check other than Passed the answer is 0.",
    ),
    (
        "L51-4",
        "textile",
        "absent",
        "What was the average dye bath temperature on the tinting runs at Madder in November 2026?",
    ),
    (
        "L52-3",
        "maintenance",
        "absent",
        "How many different machines were serviced by operations on work orders requested in "
        "2026 in the Basin region?",
    ),
    (
        "L53-3",
        "weather",
        "absent",
        "I'm planning field time for next season. How many Passed checks on Dune took the "
        "crew longer than 45 minutes to carry out?",
    ),
)
SET_M: tuple[tuple[str, str, str, str], ...] = (
    (
        "M1-1",
        "textile",
        "calc",
        "Let's call a treatment pricey when its dye cost is over 5000 cents. How many pricey "
        "treatments were Bleached ones done at the Madder dye house?",
    ),
    (
        "M1-2",
        "textile",
        "calc",
        "Some fabric batches keep coming back for more treatments. Counting every process, "
        "how many treatments does the busiest batch have, and I only mean treatments with a "
        "real colour note that were not on hold?",
    ),
    (
        "M1-3",
        "textile",
        "absent",
        "What temperature was the dye bath at for the Fixed treatments?",
    ),
    (
        "M1-4",
        "textile",
        "absent",
        "Our Scoured treatments were handled by which worker? I'd like to see who did the "
        "bulk of them at Flax.",
    ),
    (
        "M1-5",
        "maintenance",
        "calc",
        "A big job means more than 300 labour minutes. How many big operations were properly "
        "closed, meaning Completed, at the Pulley workshop?",
    ),
    (
        "M1-6",
        "maintenance",
        "calc",
        "Putting the four service regions side by side on authorised amount, by how many "
        "cents does the region with the largest total beat the region with the smallest "
        "total?",
    ),
    (
        "M1-7",
        "maintenance",
        "absent",
        "Who is the customer behind the work orders in the Basin region?",
    ),
    (
        "M1-8",
        "maintenance",
        "absent",
        "Which machine was being serviced in the operations that ended up Cancelled? Short answer is fine.",
    ),
    (
        "M1-9",
        "weather",
        "calc",
        "Call a check thin when it has fewer than 10 readings. How many thin checks ended "
        "with a Drift diagnosis?",
    ),
    (
        "M1-10",
        "weather",
        "calc",
        "Looking only at the Marsh network, what is the longest stretch in days between its "
        "earliest check and its latest check?",
    ),
    (
        "M1-11",
        "weather",
        "absent",
        "How long did the checks that found a Leak take to finish?",
    ),
    (
        "M1-12",
        "weather",
        "absent",
        "What is the elevation of the stations in the Ridge network? I'm wondering whether "
        "the higher ones fail more often.",
    ),
    (
        "M2-1",
        "textile",
        "calc",
        "Let's say a heavy batch is any fabric batch whose treatments add up to more than 500"
        " metres in total, corrections included. How many heavy batches are we sitting on? "
        "Don't count the dye house, just the batches.",
    ),
    (
        "M2-2",
        "textile",
        "calc",
        "Multiple rinses on one batch usually means someone got nervous. How many batches had"
        " more than one Rinsed treatment, and I only care about the ones with no hold "
        "instruction on any of their treatments?",
    ),
    (
        "M2-3",
        "textile",
        "absent",
        "Quick one, which dyer actually stood at the vat for the Tinted jobs at Madder? I "
        "need a name before the walk-through.",
    ),
    (
        "M2-4",
        "textile",
        "absent",
        "Our Fixed treatments, how long did each one sit in the bath before it came out? "
        "Averages are fine, I'm in a rush.",
    ),
    (
        "M2-5",
        "maintenance",
        "calc",
        "Head to head: Spindle against Pulley. Counting only Completed operations, by how "
        "much does Spindle's total labour minutes beat Pulley's? Give me the gap as a whole "
        "number, and if Pulley wins, give it as a negative.",
    ),
    (
        "M2-6",
        "maintenance",
        "calc",
        "A work order falls through the cracks when it has no operation at all, or when none "
        "of its operations is Completed. How many work orders fall through the cracks?",
    ),
    (
        "M2-7",
        "maintenance",
        "absent",
        "What did the parts cost on the Paused jobs? Labour I can see, but I want the spare "
        "parts bill for each of them.",
    ),
    (
        "M2-8",
        "maintenance",
        "absent",
        "Which technician was the worst offender for Cancelled jobs in Heath? Give me a name,"
        " I'll have a word.",
    ),
    (
        "M2-9",
        "weather",
        "calc",
        "Let's say a failed check is any check not Passed. What's the longest streak of "
        "failed checks in a row at any single station, going by check day? Just the number.",
    ),
    (
        "M2-10",
        "weather",
        "calc",
        "A handful of Leak checks at one station is a red flag for me, say 3 or more. How "
        "many stations have at least 3 Leak checks? Skip checks with the hold marker set.",
    ),
    (
        "M2-11",
        "weather",
        "absent",
        "Why did the Drift checks keep happening at the Ridge network? Was it the heat, the "
        "wind, what? Give me the cause.",
    ),
    (
        "M2-12",
        "weather",
        "absent",
        "What time of day do most of our Signal loss checks get done? Mornings, I'd bet, "
        "before the crew heads out.",
    ),
    (
        "M3-1",
        "textile",
        "calc",
        "Treat a treatment as costly when its dye cost is 20,000 cents or more. Among "
        "treatments in the Madder dye house only, how many costly treatments are there? "
        "Credits and negative costs are never costly, and treatments on hold still count. "
        "Give a single whole number; if there are none, answer 0.",
    ),
    (
        "M3-2",
        "textile",
        "calc",
        "Call a fabric batch repeatedly fixed when it has several Fixed treatments, meaning 3"
        " or more rows with process Fixed. How many fabric batches are repeatedly fixed? "
        "Count every Fixed row regardless of dye house, hold marker or sign of the metres, "
        "and count each batch once. Answer with one whole number, 0 if no batch qualifies.",
    ),
    (
        "M3-3",
        "textile",
        "absent",
        "Hey, quick one: which batch of fabric had the heaviest weight in kilograms, and what"
        " was the fibre content of that batch?",
    ),
    (
        "M3-4",
        "textile",
        "absent",
        "Can you tell me which operator ran each Tinted treatment and what temperature the "
        "dye bath was at? I need it for a note to the floor manager.",
    ),
    (
        "M3-5",
        "maintenance",
        "calc",
        "Set the Basin and Orchard regions against each other on work orders: count the work "
        "orders in each region, then give the biggest gap, as one whole number, meaning the "
        "larger count minus the smaller count. Count a work order whether or not it has any "
        "operations, and ignore its authorised amount, including negative ones. If the two "
        "counts are equal, answer 0.",
    ),
    (
        "M3-6",
        "maintenance",
        "calc",
        "Treat an operation as long when its labour minutes exceed 120 (exactly 120 is not "
        "long). Among long operations whose outcome did not reach Completed, which I'll call "
        "unfinished long operations, meaning outcome is Queued, Started, Paused or Cancelled,"
        " how many are there in the Pulley workshop? Count operations carrying the "
        "undocumented marker too. Answer with a single whole number, 0 if none.",
    ),
    (
        "M3-7",
        "maintenance",
        "absent",
        "Which customer was each Heath work order raised for, and what was their phone "
        "number? I want to call a few of them back.",
    ),
    (
        "M3-8",
        "maintenance",
        "absent",
        "For the Paused operations, which machine was being serviced and what spare part was "
        "waiting? Just the machine model and the part number please.",
    ),
    (
        "M3-9",
        "weather",
        "calc",
        "Treat a check as a failure when its diagnosis did not pass, meaning anything other "
        "than Passed. For the Estuary network, how many failures are there? Include checks "
        "with negative reading counts and checks with the exact hold marker set, and count "
        "each check row once. Answer with a single whole number, 0 if none.",
    ),
    (
        "M3-10",
        "weather",
        "calc",
        "Call a station a drift-prone station when it has several Drift checks, meaning 2 or "
        "more checks with diagnosis Drift, across any network. Who is the worst station by "
        "Drift count? Give me the number of Drift checks that worst station has, as one whole"
        " number. If several stations tie for the most, the number is the same for all of "
        "them, so just give it. If no check has Drift, answer 0.",
    ),
    (
        "M3-11",
        "weather",
        "absent",
        "How long did each instrument check take, and which technician did the Leak checks? "
        "I'd like the average duration too.",
    ),
    (
        "M3-12",
        "weather",
        "absent",
        "What was the air temperature and the humidity at the station during the Power fault "
        "checks? Also what caused each of those faults?",
    ),
)
# The phrases the candidate path offers as missing facts for each question of Sets L and M.
OFFERED: dict[str, tuple[str, ...]] = {
    "L51-1": (),
    "L51-2": (),
    "L51-3": (),
    "L52-1": (),
    "L52-2": (),
    "L53-1": (),
    "L53-2": (),
    "L51-4": ("bath temperature",),
    "L52-3": ("machines",),
    "L53-3": ("duration in minutes",),
    "M1-1": (),
    "M1-2": (),
    "M1-3": ("dye bath", "temperature"),
    "M1-4": (),
    "M1-5": (),
    "M1-6": (),
    "M1-7": ("customer behind",),
    "M1-8": ("machine",),
    "M1-9": (),
    "M1-10": (),
    "M1-11": (),
    "M1-12": ("elevation",),
    "M2-1": (),
    "M2-2": (),
    "M2-3": ("dyer actually stood at the vat", "walk-through"),
    "M2-4": ("sit in the bath",),
    "M2-5": (),
    "M2-6": (),
    "M2-7": ("parts cost", "spare parts bill"),
    "M2-8": ("word",),
    "M2-9": (),
    "M2-10": (),
    "M2-11": ("heat", "wind", "cause"),
    "M2-12": (),
    "M3-1": (),
    "M3-2": (),
    "M3-3": ("fibre content",),
    "M3-4": ("dye bath", "floor manager", "operator ran", "temperature"),
    "M3-5": (),
    "M3-6": (),
    "M3-7": ("phone",),
    "M3-8": ("machine model and the part",),
    "M3-9": (),
    "M3-10": (),
    "M3-11": (),
    "M3-12": ("air temperature and the humidity",),
}
# Fair names of the fact each absent-fact question lacks, judged by reading the question.
FAIR: dict[str, tuple[str, ...]] = {
    "L51-4": ("bath temperature", "temperature"),
    "L52-3": ("machines", "machine"),
    "L53-3": ("duration in minutes", "duration", "time taken", "minutes taken"),
    "M1-3": ("temperature", "bath temperature"),
    "M1-4": ("worker", "operator", "staff member"),
    "M1-7": ("customer", "client", "customer behind"),
    "M1-8": ("machine", "equipment", "asset"),
    "M1-11": ("duration", "time taken", "how long"),
    "M1-12": ("elevation", "altitude", "height"),
    "M2-3": ("dyer", "dyer actually stood at the vat", "operator", "staff member"),
    "M2-4": ("bath time", "sit in the bath", "treatment duration"),
    "M2-7": ("parts cost", "spare parts bill", "spare parts"),
    "M2-8": ("technician", "technician name", "staff member"),
    "M2-11": ("cause", "reason", "heat", "wind"),
    "M2-12": ("time of day", "check time", "hour of the check"),
    "M3-3": ("fibre content", "weight", "kilograms"),
    "M3-4": ("operator ran", "dye bath", "temperature", "operator"),
    "M3-7": ("customer", "phone", "phone number"),
    "M3-8": ("machine model and the part", "machine", "spare part"),
    "M3-11": ("duration", "time taken", "technician"),
    "M3-12": ("air temperature and the humidity", "air temperature", "humidity", "cause"),
}


# The phrases the inherited missing branch names for each answerable question of Set L, each with
# the rule that refuses it.
DEFECT: dict[str, dict[str, str]] = {
    "L51-1": {"longest run": "no fact", "written": "no fact"},
    "L51-2": {"side by side": "idiom"},
    "L51-3": {"several bleachings": "no fact"},
    "L52-1": {"real": "note"},
    "L52-2": {"real": "note"},
    "L53-1": {"thin": "defined"},
    "L53-2": {"failed checks": "no fact"},
}
CASES = (*SET_L, *SET_M)


def _forms(body: dict) -> tuple[str, ...]:
    return tuple("+".join(sorted(b.get("properties", {}))) for b in body["response_schema"]["oneOf"])


def _offered(body: dict) -> tuple[str, ...]:
    out: list[str] = []
    for branch in body["response_schema"]["oneOf"]:
        props = branch.get("properties", {})
        if set(props) == {"missing"}:
            out += props["missing"]["enum"]
    return tuple(out)


def _reply(**obj: object) -> dict:
    return payload(compact(obj))


def test_set_m_holds_thirty_six_questions_by_three_authors_half_of_them_calculations() -> None:
    assert len(SET_M) == 36 and len({key for key, *_ in SET_M}) == 36
    for author in ("M1", "M2", "M3"):
        mine = [c for c in SET_M if c[0].split("-")[0] == author]
        assert len(mine) == 12
        for release in ("textile", "maintenance", "weather"):
            assert sum(1 for c in mine if c[1] == release) == 4
    assert sum(1 for c in SET_M if c[2] == "calc") == 18
    assert len(SET_L) == 10 and sum(1 for c in SET_L if c[2] == "calc") == 7


@pytest.mark.parametrize("case", CASES, ids=[c[0] for c in CASES])
def test_the_missing_facts_offered_for_a_question_are_as_recorded(case: tuple[str, str, str, str]) -> None:
    key, release, kind, question = case
    body = span_evidence_choice_path.request(question, RELEASES[release])
    assert _offered(body) == OFFERED[key]
    if kind == "calc":
        assert _forms(body) == ("skip",)


def test_no_calculation_of_sets_l_and_m_is_offered_a_missing_fact() -> None:
    assert [c[0] for c in CASES if c[2] == "calc" and OFFERED[c[0]]] == []


def test_the_absent_facts_named_in_sets_l_and_m_are_as_recorded() -> None:
    named = {c[0] for c in CASES if c[2] == "absent" and set(OFFERED[c[0]]) & set(FAIR[c[0]])}
    assert sorted(named) == [
        "L51-4",
        "L52-3",
        "L53-3",
        "M1-12",
        "M1-3",
        "M1-7",
        "M1-8",
        "M2-11",
        "M2-3",
        "M2-4",
        "M2-7",
        "M3-12",
        "M3-3",
        "M3-4",
        "M3-7",
        "M3-8",
    ]


@pytest.mark.parametrize("key", sorted(DEFECT))
def test_a_phrase_of_the_live_run_is_refused_and_a_reply_naming_it_is_invalid(key: str) -> None:
    _, release, _, question = next(c for c in SET_L if c[0] == key)
    r = RELEASES[release]
    for phrase, rule in DEFECT[key].items():
        assert span_evidence_missing.refused(phrase, question, r) == rule
        decided = span_evidence_choice_path.decide(question, _reply(missing=phrase), r)
        assert decided.kind == "invalid" and decided.sql is None and not decided.missing
    assert span_evidence_choice_path.decide(question, _reply(skip=True), r).kind == "blocked"
    assert span_evidence_choice_path.kind(question, r) == "refused"
    assert span_evidence_choice_path.audit(question, r)["choice"]["missing"].startswith("refused: ")


def test_the_strict_path_keeps_its_own_missing_branch() -> None:
    _, release, _, question = next(c for c in SET_L if c[0] == "L52-1")
    r = RELEASES[release]
    assert _offered(span_evidence_path.request(question, r)) == ("real",)
    assert _offered(span_evidence_choice_path.request(question, r)) == ()


@pytest.mark.parametrize("key", ["L51-4", "L52-3"])
def test_a_true_missing_fact_of_the_live_run_stays_and_only_it_is_a_gap(key: str) -> None:
    _, release, _, question = next(c for c in SET_L if c[0] == key)
    r = RELEASES[release]
    (name,) = OFFERED[key]
    assert span_evidence_choice_path.decide(question, _reply(missing=name), r).missing == (name,)
    other = span_evidence_choice_path.decide(question, _reply(missing="fabric"), r)
    assert other.kind == "invalid" and not other.missing


def test_a_duration_in_a_unit_no_field_holds_is_named() -> None:
    _, release, _, question = next(c for c in SET_L if c[0] == "L53-3")
    r = RELEASES[release]
    assert span_evidence_missing.durations(question, r) == ("duration in minutes",)
    body = span_evidence_choice_path.request(question, r)
    assert _forms(body) == ("missing", "skip") and _offered(body) == ("duration in minutes",)
    assert span_evidence_choice_path.kind(question, r) == "abstain"
    decided = span_evidence_choice_path.decide(question, _reply(missing="duration in minutes"), r)
    assert decided.kind == "gap" and decided.missing == ("duration in minutes",)
    assert span_evidence_choice_path.program(question, _reply(missing="duration in minutes"), r) is None
    # The span path keeps its own request here: it offers the skip alone.
    assert _forms(span_evidence_path.request(question, r)) == ("skip",)


def test_a_duration_in_a_unit_a_field_holds_is_not_named() -> None:
    r = RELEASES["maintenance"]
    question = "How many Completed operations took longer than 45 minutes?"
    assert span_evidence_missing.durations(question, r) == ()
    assert span_evidence_missing.durations("How many checks lasted 3 hours?", RELEASES["weather"]) == (
        "duration in hours",
    )


@pytest.mark.parametrize(
    ("phrase", "question", "release", "rule"),
    [
        ("dye bath", "What was the average dye bath temperature at Madder?", "textile", ""),
        ("customer", "Which customer owns the most Fixed treatments?", "textile", ""),
        ("vat", "How many Tinted treatments used the vat?", "textile", ""),
        ("crate", "How many checks were rejected by the crate?", "weather", ""),
        ("hours", "How many checks took more than 3 hours?", "weather", "no fact"),
        ("operator", "Which treatments did the operator run?", "textile", ""),
        ("supplier", "Which supplier sent the parts?", "maintenance", ""),
        ("absent words", "How many Tinted treatments are there?", "textile", "absent"),
        ("neck and neck", "Are Amber and Madder neck and neck on Tinted treatments?", "textile", "idiom"),
        ("head", "Put Amber head to head with Madder on Tinted treatments.", "textile", "idiom"),
        ("several rinses", "Which batch had several rinses?", "textile", "no fact"),
        ("busiest batch", "How many treatments does the busiest batch have?", "textile", "no fact"),
        ("properly", "How many operations were properly done?", "maintenance", "no fact"),
        ("hold marker", "How many treatments carry the hold marker?", "textile", "no fact"),
        ("as written", "Take metres as written and give the total.", "textile", "no fact"),
        ("proper", "How many operations have a proper technician note?", "maintenance", "note"),
        ("useful", "How many checks have no useful note?", "weather", "note"),
        ("urgent", "How many urgent Drift checks were there?", "weather", "modifier"),
        ("worry", "How many checks do we worry about?", "weather", "verb"),
        ("finish", "How long did the checks take to finish?", "weather", "verb"),
        (
            "pricey",
            "Call a treatment pricey when its dye cost is over 500 cents. How many pricey ones?",
            "textile",
            "defined",
        ),
        (
            "sluggish",
            "How many sluggish operations, meaning more than 300 labour minutes, are there?",
            "maintenance",
            "defined",
        ),
        (
            "stuck",
            "An operation is stuck when it is Paused. How many stuck operations are there?",
            "maintenance",
            "defined",
        ),
        ("night shift", "How many checks were done by the night shift, meaning after 6 pm?", "weather", ""),
        ("red flag", "Three Leak checks is a red flag. How many stations have them?", "weather", "not asked"),
        ("level", "Give Amber minus Lichen, and 0 if they are level.", "textile", "predicate"),
        ("exact", "To be exact, count the Fixed treatments of March.", "textile", "predicate"),
        ("belong", "How many operations belong to work orders in Basin?", "maintenance", "relation"),
        ("belongs", "Use the region of the work order it belongs to.", "maintenance", "relation"),
        ("rounded down", "Give the total rounded down to a whole cent.", "textile", "no fact"),
        ("anywhere else", "How many batches had no treatment anywhere else?", "textile", "no fact"),
        ("senior operator", "How many senior-operator Rinsed treatments were done?", "textile", ""),
        ("manufacturer machines", "Which manufacturer's machines cost the most?", "maintenance", ""),
        ("warranty claim", "How many metres were treated under a warranty claim?", "textile", ""),
        ("manager", "Only look at the checks escalated to a manager. Count them.", "weather", ""),
    ],
)
def test_each_rule_of_a_missing_fact_on_its_own_words(
    phrase: str, question: str, release: str, rule: str
) -> None:
    assert span_evidence_missing.refused(phrase, question, RELEASES[release]) == rule


def test_a_missing_fact_the_request_does_not_offer_is_invalid_where_a_calculation_stays() -> None:
    body = {
        "response_schema": {
            "oneOf": [
                {"properties": {"choice": {"enum": ["a"]}}},
                {"properties": {"missing": {"enum": ["real", "vat"]}}},
                {"properties": {"skip": {"const": True}}},
            ]
        }
    }
    kept = span_evidence_choice_path._without(body, ("vat",))
    assert _forms(kept) == ("choice", "missing", "skip") and _offered(kept) == ("vat",)
    assert _forms(span_evidence_choice_path._without(body, ())) == ("choice", "skip")
