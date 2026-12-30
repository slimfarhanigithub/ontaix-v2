"""Breadth of specification-style questions on two novel releases built here.

PARCEL is one table of parcel scans per courier route. GRANT is a table of review steps with a
parent table of grant applications. Neither shares a word with any fixture.

For each of six classes (a staged selection of entities and a second aggregate, a literal date
window, a row bound on a measure, a spread across areas, a calendar span, a parent and its
details) there are three sets of at least three wordings in different voices: terse,
step-numbered, and chatty with clarifications. No wording was adjusted to the reader. The first
set was written before the staged reader existed, by the author of the reader; the second after
the reader existed, and the reader was then widened on what it could not read; the third after
that widening, with no change to the reader afterwards. The third set is the measure of reach on
wording the reader was not written beside.

Every wording must either reach a public choice whose admitted statement returns the hand-worked
number on directed rows, or be refused with no calculation offered, or be left to the earlier
wire on which a model drafts a typed plan that the platform then checks ("draft": no number is
reached without a model, so none is claimed here). None may return another number, and none may
offer a missing fact: the wordings name only data the release holds. `reach` reports exact,
refused, drafted and wrong per class.
"""

from __future__ import annotations

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from trial import span_path, span_staged
from trial.framework_compare import payload
from trial.related_data import bind
from trial.span_staged_eval import detail, execute, parent, reference
from trial.suggestion_catalog import compact

PARCEL = EventRelease(
    table="memory.ops.portable_71_parcel_scans",
    revision="scans-01",
    scope="approved-depots",
    item="parcel scan",
    entity="courier route",
    fields=(
        "scan_id",
        "route_id",
        "scan_day",
        "scan_code",
        "parcel_count",
        "surcharge_cents",
        "driver_note",
        "depot_name",
        "manual_review",
    ),
    states=(
        ("Delivered", "D"),
        ("Returned", "R"),
        ("Damaged", "G"),
        ("Misrouted", "M"),
        ("Customs hold", "H"),
    ),
    areas=("Harbour", "Quarry", "Tannery", "Foundry"),
    permitted_areas=("Harbour", "Quarry", "Tannery", "Foundry"),
    flag="manual review",
    definition="marker",
)
GRANT = bind(
    EventRelease(
        table="memory.ops.portable_72_review_steps",
        revision="steps-01",
        scope="approved-offices",
        item="review step",
        entity="grant application",
        fields=(
            "step_id",
            "application_id",
            "step_day",
            "verdict_code",
            "reviewer_minutes",
            "fee_cents",
            "reviewer_note",
            "office",
            "unsigned",
        ),
        states=(("Assigned", "A"), ("Scored", "S"), ("Returned", "R"), ("Approved", "P"), ("Declined", "D")),
        areas=("Canal", "Bridge", "Tower"),
        permitted_areas=("Canal", "Bridge", "Tower"),
        flag="unsigned step",
        definition="blank",
    ),
    "portable_72_grant_applications",
    ("application_id", "submission_day", "requested_cents", "funding_stream"),
    ("Arts", "Science", "Heritage", "Sport"),
    "grants-01",
)


def _feb(day: int) -> str:
    return f"2024-02-{day:02d}"


# Staged selection on PARCEL. Route totals: 1 is 550, 2 is 500, 3 is -50, 4 is 1000, 5 is 2000 and
# 6 is 0, so each bound has a route exactly on it.
P_STAGED = [
    detail(1, _feb(1), "D", "Harbour", 2, 300),
    detail(1, _feb(2), "G", "Harbour", 4, 300),
    detail(1, _feb(3), "R", "Quarry", 2, -50, True),
    detail(2, _feb(1), "G", "Harbour", 1, 500),
    detail(2, _feb(2), "G", "Harbour", 5, 0),
    detail(3, _feb(1), "R", "Quarry", 3, -200),
    detail(3, _feb(2), "R", "Quarry", 2, -100),
    detail(3, _feb(3), "G", "Quarry", 1, 100),
    detail(3, _feb(4), "R", "Quarry", 6, 150),
    detail(4, _feb(1), "D", "Tannery", 1, 1000, True),
    detail(4, _feb(2), "D", "Tannery", 1, 0, True),
    detail(5, _feb(1), "G", "Tannery", 1, 2000),
    detail(5, _feb(2), "R", "Tannery", 3, 0),
    detail(6, _feb(1), "R", "Foundry", 4, 0),
]
# Date window on PARCEL: a row the day before, on each end, inside, and the day after.
P_WINDOW = [
    detail(1, _feb(2), "D", "Harbour", 4, 100),
    detail(1, _feb(3), "D", "Harbour", 3, 200),
    detail(2, _feb(5), "R", "Quarry", 5, -70, True),
    detail(2, _feb(7), "D", "Quarry", 2, 40),
    detail(3, _feb(10), "G", "Tannery", 6, 500),
    detail(3, _feb(10), "D", "Tannery", 1, 9, True),
    detail(4, _feb(11), "D", "Foundry", 7, 1000),
]
# Row bounds on PARCEL: a row exactly on each bound.
P_BOUND = [
    detail(1, _feb(1), "M", "Harbour", 5, 100),
    detail(1, _feb(2), "M", "Harbour", 7, -30),
    detail(2, _feb(1), "M", "Quarry", 4, 1000),
    detail(2, _feb(2), "D", "Quarry", 5, 7),
    detail(3, _feb(1), "H", "Tannery", 0, 50),
    detail(3, _feb(2), "H", "Tannery", 1, 20),
    detail(3, _feb(3), "H", "Tannery", 3, -5),
    detail(4, _feb(1), "D", "Foundry", 3, 1),
    detail(4, _feb(2), "D", "Foundry", 4, 2),
    detail(4, _feb(3), "D", "Foundry", 1, 3),
    detail(4, _feb(4), "D", "Foundry", 6, 4),
    detail(4, _feb(5), "G", "Foundry", 2, 9),
]
# Spread on PARCEL: Foundry has no scan at all and Tannery has no Returned scan.
P_SPREAD = [
    detail(1, _feb(1), "R", "Harbour"),
    detail(1, _feb(2), "R", "Harbour"),
    detail(2, _feb(1), "R", "Harbour"),
    detail(3, _feb(1), "D", "Harbour"),
    detail(4, _feb(1), "G", "Harbour"),
    detail(5, _feb(1), "M", "Harbour"),
    detail(5, _feb(2), "G", "Harbour"),
    detail(9, _feb(1), "M", "Harbour"),
    detail(1, _feb(3), "R", "Quarry"),
    detail(2, _feb(2), "D", "Quarry"),
    detail(6, _feb(1), "D", "Quarry"),
    detail(6, _feb(2), "D", "Quarry"),
    detail(6, _feb(3), "D", "Quarry"),
    detail(7, _feb(1), "M", "Quarry"),
    detail(3, _feb(2), "D", "Tannery"),
    detail(8, _feb(1), "G", "Tannery"),
]
# Calendar spans on PARCEL. Route 1 has two Damaged scans on one day; route 4 two Returned scans
# on one day.
P_SPAN = [
    detail(1, _feb(1), "G", "Harbour"),
    detail(1, _feb(1), "G", "Harbour"),
    detail(1, _feb(20), "D", "Harbour"),
    detail(2, _feb(3), "G", "Quarry"),
    detail(2, _feb(8), "G", "Quarry"),
    detail(2, _feb(1), "R", "Quarry"),
    detail(2, _feb(2), "R", "Quarry"),
    detail(2, _feb(28), "D", "Quarry"),
    detail(3, _feb(10), "G", "Tannery"),
    detail(3, _feb(12), "G", "Tannery"),
    detail(3, _feb(19), "G", "Tannery"),
    detail(3, _feb(5), "R", "Tannery"),
    detail(3, _feb(25), "R", "Tannery"),
    detail(4, _feb(4), "R", "Foundry"),
    detail(4, _feb(4), "R", "Foundry"),
    detail(4, _feb(1), "D", "Foundry"),
    detail(4, _feb(29), "D", "Foundry"),
]

# Staged selection on GRANT. Fee sums: 1 is 200, 2 is 301, 3 is 0, 4 is 300, 5 is 600; application
# 6 has no review step.
G_STAGED_PARENTS = [
    parent(1, "2024-01-02", 100, "Arts"),
    parent(2, "2024-01-02", 100, "Arts"),
    parent(3, "2024-01-02", 100, "Science"),
    parent(4, "2024-01-02", 100, "Science"),
    parent(5, "2024-01-02", 100, "Heritage"),
    parent(6, "2024-01-02", 100, "Sport"),
]
G_STAGED = [
    detail(1, _feb(1), "S", "Canal", 30, 100),
    detail(1, _feb(2), "S", "Canal", 20, 100),
    detail(1, _feb(3), "D", "Canal", 10, 0, True),
    detail(2, _feb(1), "S", "Bridge", 40, 300),
    detail(2, _feb(2), "P", "Bridge", 5, 1),
    detail(3, _feb(1), "S", "Tower", 15, 50),
    detail(3, _feb(2), "D", "Tower", 5, -50),
    detail(3, _feb(3), "D", "Tower", 5, 0),
    detail(4, _feb(1), "A", "Canal", 10, 300, True),
    detail(4, _feb(2), "D", "Canal", 10, 0),
    detail(5, _feb(1), "D", "Bridge", 60, 500, True),
    detail(5, _feb(2), "D", "Bridge", 1, 100, True),
    detail(5, _feb(3), "S", "Bridge", 7, 0),
]
G_WINDOW_PARENTS = [parent(1, "2024-01-02", 100, "Arts"), parent(2, "2024-01-02", 100, "Sport")]
G_WINDOW = [
    detail(1, "2024-02-28", "A", "Canal"),
    detail(1, "2024-03-01", "S", "Canal"),
    detail(1, "2024-03-02", "S", "Canal"),
    detail(2, "2024-03-02", "P", "Bridge"),
    detail(2, "2024-03-14", "P", "Bridge"),
    detail(2, "2024-03-15", "D", "Bridge"),
    detail(2, "2024-03-15", "D", "Tower"),
    detail(1, "2024-03-20", "D", "Tower"),
]
G_BOUND = [
    detail(1, _feb(1), "P", "Canal", 30, 10),
    detail(1, _feb(2), "P", "Canal", 29, 100),
    detail(2, _feb(1), "P", "Bridge", 45, -3),
    detail(2, _feb(2), "S", "Bridge", 60, 1000),
]
# Parent and detail on GRANT. Application 5 has no review step and Sport has no application.
G_PARENTS = [
    parent(1, "2024-01-10", 1000, "Arts"),
    parent(2, "2024-01-05", 500, "Arts"),
    parent(3, "2024-01-20", 700, "Science"),
    parent(4, "2024-01-01", 300, "Heritage"),
    parent(5, "2024-01-15", 2500, "Science"),
]
G_STEPS = [
    detail(1, "2024-01-11", "A", "Canal", 0, 50),
    detail(1, "2024-01-15", "S", "Canal", 0, 20),
    detail(1, "2024-01-30", "P", "Canal", 0, 10, True),
    detail(1, "2024-02-10", "P", "Canal", 0, 0),
    detail(2, "2024-01-09", "S", "Bridge", 0, 100),
    detail(2, "2024-01-12", "S", "Bridge", 0, 5),
    detail(2, "2024-01-20", "D", "Bridge", 0, 0),
    detail(3, "2024-02-01", "P", "Tower", 0, 60, True),
    detail(3, "2024-02-05", "S", "Tower", 0, 30, True),
    detail(4, "2024-01-02", "A", "Canal", 0, 99),
]

# (class, release, rows, parent rows, hand-worked number, wording)
CASES = [
    (
        "staged",
        PARCEL,
        P_STAGED,
        None,
        2,  # routes 1, 4 and 5 are kept; they hold 1, 0 and 1 Damaged scans
        "Per courier route, total the surcharge cents over all its parcel scans. Keep routes with a total "
        "above 500 cents. How many Damaged parcel scans do the kept routes have?",
    ),
    (
        "staged",
        PARCEL,
        P_STAGED,
        None,
        2,  # only route 3 is kept; two of its Returned scans hold 3 parcels or more
        "Step 1: for each courier route, sum surcharge_cents across all of its parcel scans (refunds are "
        "negative and reduce the sum). Step 2: keep only the courier routes whose sum is below 0. Step 3: "
        "count the parcel scans of the kept routes that are Returned and have a parcel_count of at least 3. "
        "Return a single integer.",
    ),
    (
        "staged",
        PARCEL,
        P_STAGED,
        None,
        1,  # routes 4 and 5 are kept; only route 4 has a scan marked for manual review
        "I'd like you to first work out, for every courier route, the sum of surcharge cents over all of "
        "its parcel scans - negative surcharges pull the sum down. Then keep just the routes where that sum "
        "is at least 1000 cents (exactly 1000 counts). Finally, tell me how many of the kept routes have at "
        "least one parcel scan marked for manual review. If no route is kept, the answer is 0.",
    ),
    (
        "staged",
        GRANT,
        G_STAGED,
        G_STAGED_PARENTS,
        65,  # applications 1, 3 and 6 are kept; Scored minutes 30 + 20 and 15
        "For each grant application, add up fee cents over its review steps. Keep applications whose sum is "
        "at most 200 cents. What is the total reviewer_minutes of the Scored review steps of the kept "
        "applications?",
    ),
    (
        "staged",
        GRANT,
        G_STAGED,
        G_STAGED_PARENTS,
        1,  # applications 2 and 5 are kept; only 5 has an unsigned step
        "First, for every grant application, add up the fee_cents of all its review steps. Second, keep the "
        "grant applications whose sum is strictly greater than 300 cents. Third, how many of the kept grant "
        "applications have at least one unsigned step? Count each application once.",
    ),
    (
        "staged",
        GRANT,
        G_STAGED,
        G_STAGED_PARENTS,
        4,  # applications 1, 2, 4 and 5 are kept; Declined steps 1, 0, 1 and 2
        "Could you take each grant application and total the fee cents of all its review steps, then keep "
        "only those applications whose total is more than 0 cents, and tell me how many Declined review "
        "steps the kept applications have in all? Every matching step counts, and the answer is 0 if "
        "nothing is kept.",
    ),
    (
        "window",
        PARCEL,
        P_WINDOW,
        None,
        11,  # unflagged scans of 3, 7 and 10 February: 3 + 2 + 6
        "Sum of parcel_count for parcel scans from 2024-02-03 to 2024-02-10, both days included, without "
        "manual review?",
    ),
    (
        "window",
        PARCEL,
        P_WINDOW,
        None,
        740,  # 200 + 40 + 500
        "Step 1: keep only parcel scans made on or after 3 February 2024 and on or before 10 February 2024. "
        "Step 2: among them, drop the ones marked for manual review. Step 3: add up surcharge_cents; "
        "negative surcharges lower the sum. Return a single integer.",
    ),
    (
        "window",
        PARCEL,
        P_WINDOW,
        None,
        3,  # Delivered on 3, 7 and 10 February
        "Looking only at the parcel scans dated between 3 February 2024 and 10 February 2024 (inclusive at "
        "both ends), how many of them are Delivered? Please count every matching scan row once.",
    ),
    (
        "window",
        GRANT,
        G_WINDOW,
        G_WINDOW_PARENTS,
        3,  # two steps on 2 March and one on 14 March
        "How many review steps took place after 2024-03-01 and before 2024-03-15, with both of those days "
        "excluded?",
    ),
    (
        "bound",
        PARCEL,
        P_BOUND,
        None,
        70,  # 100 - 30
        "Total surcharge_cents of Misrouted parcel scans with parcel_count of 5 or more?",
    ),
    (
        "bound",
        PARCEL,
        P_BOUND,
        None,
        15,  # 20 - 5
        "Step 1: take the Customs hold parcel scans. Step 2: keep those whose parcel_count is strictly "
        "greater than 0. Step 3: report the sum of their surcharge_cents. Refunds are negative and reduce "
        "the sum.",
    ),
    (
        "bound",
        PARCEL,
        P_BOUND,
        None,
        2,  # Delivered scans of 3 and 1 parcels
        "Out of all the Delivered parcel scans, I only care about the ones where the parcel count is below 4 "
        "(so 4 itself does not count) - how many such scans are there? Just give me one whole number.",
    ),
    (
        "bound",
        GRANT,
        G_BOUND,
        G_WINDOW_PARENTS,
        7,  # 10 - 3
        "What is the sum of fee cents over Approved review steps whose reviewer_minutes is at least 30 (30 "
        "itself counts)?",
    ),
    (
        "spread",
        PARCEL,
        P_SPREAD,
        None,
        2,  # Harbour 2, Quarry 1, Tannery 0, Foundry 0
        "Per depot, count the courier routes with at least one Returned parcel scan there. Largest count "
        "minus smallest count? Depots with none count as 0.",
    ),
    (
        "spread",
        PARCEL,
        P_SPREAD,
        None,
        3,  # Harbour 3, Quarry 1, Tannery 1, Foundry 0
        "Step 1: for each depot, count the distinct courier routes that have at least one Damaged or "
        "Misrouted parcel scan at that depot. Step 2: include every depot, using 0 for a depot with no such "
        "route. Step 3: report the difference between the highest and the lowest of these counts.",
    ),
    (
        "spread",
        PARCEL,
        P_SPREAD,
        None,
        4,  # Harbour 1, Quarry 4, Tannery 1, Foundry 0
        "For every depot, please count how many Delivered parcel scans it has, and then tell me how many "
        "more the depot with the most has than the depot with the fewest. Every depot must be included, with "
        "0 when it has none.",
    ),
    (
        "span",
        PARCEL,
        P_SPAN,
        None,
        9,  # route 2 spans 5 days, route 3 spans 9; route 1 has one Damaged day
        "For each courier route with Damaged parcel scans on at least two different days: days from its "
        "first to its last Damaged scan_day. What is the largest such number? 0 if no route qualifies.",
    ),
    (
        "span",
        PARCEL,
        P_SPAN,
        None,
        28,  # route 4 runs from 1 to 29 February
        "Step 1: for every courier route, find the first scan_day and the last scan_day over all of its "
        "parcel scans. Step 2: take the number of days from the first to the last. Step 3: report the "
        "largest of these numbers, or 0 when there are no parcel scans.",
    ),
    (
        "span",
        PARCEL,
        P_SPAN,
        None,
        20,  # route 2 spans 1 day, route 3 spans 20; route 4 has one Returned day
        "I want to know the longest stretch, in days, between a courier route's first Returned parcel scan "
        "and its last Returned parcel scan. Only routes with Returned scans on two or more different days "
        "qualify; give 0 if none do.",
    ),
    (
        "parent",
        GRANT,
        G_STEPS,
        G_PARENTS,
        20,  # application 1 waits 20 days, application 3 waits 12
        "For each grant application with an Approved review step: days from its submission day to its first "
        "Approved step day. Longest such wait in days?",
    ),
    (
        "parent",
        GRANT,
        G_STEPS,
        G_PARENTS,
        3200,  # Arts 1500, Science 3200, Heritage 300, Sport 0
        "Step 1: add up requested cents by funding stream, counting each grant application once. Step 2: "
        "include every funding stream, with 0 for a stream that has no application. Step 3: report the "
        "difference between the highest and the lowest of these sums.",
    ),
    (
        "parent",
        GRANT,
        G_STEPS,
        G_PARENTS,
        16,  # applications 1, 2 and 3 wait 5, 4 and 16 days
        "Please take every grant application that has at least one Scored review step and work out the "
        "number of days from its submission_day to its first Scored step_day; what is the largest of these "
        "waits? Answer 0 if no application qualifies.",
    ),
    (
        "parent",
        GRANT,
        G_STEPS,
        G_PARENTS,
        4,  # totals 80, 105, 90, 99 and, with no step, 0
        "Per grant application, total fee cents over its review steps. Keep applications whose total is "
        "below 100 cents. How many applications are kept?",
    ),
    (
        "parent",
        GRANT,
        G_STEPS,
        G_PARENTS,
        1700,  # applications 1 and 3 have unsigned steps: 1000 + 700
        "Step 1: for each grant application, count its unsigned steps. Step 2: keep the grant applications "
        "with at least one unsigned step. Step 3: add up the requested cents of the kept applications, each "
        "application once.",
    ),
    (
        "parent",
        GRANT,
        G_STEPS,
        G_PARENTS,
        3200,
        "What is the gap between the funding stream with the highest total requested cents and the one with "
        "the lowest, when each grant application is counted once and a stream with no application counts "
        "as 0?",
    ),
]
# A second set, written after the staged reader existed and run once: nothing in the reader was
# changed for it, so it measures the reach on wordings the reader was not written beside.
LATER = [
    (
        "staged",
        PARCEL,
        P_STAGED,
        None,
        2,  # routes 4 and 5 are kept; route 4 has two Delivered scans
        "Work out each courier route's total surcharge_cents. Routes whose total is 1000 cents or more are "
        "kept. Report how many parcel scans of the kept routes were Delivered.",
    ),
    (
        "staged",
        PARCEL,
        P_STAGED,
        None,
        12,  # only route 3 has two Returned scans or more: 3 + 2 + 1 + 6
        "1) Compute the number of Returned parcel scans for each courier route. 2) Discard every route with "
        "fewer than 2 such scans. 3) For the routes that remain, give the sum of parcel_count over all of "
        "their scans.",
    ),
    (
        "staged",
        GRANT,
        G_STAGED,
        G_STAGED_PARENTS,
        1,  # applications 1, 3 and 6 are kept; one unsigned step, in application 1
        "We need the grant applications whose review steps add up to less than 300 fee cents in total. For "
        "those applications only, how many review steps are unsigned? An application without any review "
        "step has a total of 0.",
    ),
    (
        "window",
        PARCEL,
        P_WINDOW,
        None,
        2,  # Delivered on 3 and 7 February; 10 February is excluded
        "Count the Delivered parcel scans whose scan_day falls on or after 2024-02-03 and before 2024-02-10.",
    ),
    (
        "window",
        PARCEL,
        P_WINDOW,
        None,
        4,  # 5, 7, 10 and 10 February
        "How many parcel scans were there from 5 February 2024 through 10 February 2024, counting both the "
        "5th and the 10th?",
    ),
    (
        "window",
        GRANT,
        G_WINDOW,
        G_WINDOW_PARENTS,
        2,  # Approved on 2 and 14 March
        "Step 1: take the review steps with a step_day no earlier than 2 March 2024. Step 2: of those, keep "
        "the ones with a step_day no later than 14 March 2024. Step 3: how many are Approved?",
    ),
    (
        "bound",
        PARCEL,
        P_BOUND,
        None,
        3,  # Delivered scans of 5, 4 and 6 parcels
        "How many Delivered parcel scans carry more than 3 parcels? A scan with exactly 3 is not counted.",
    ),
    (
        "bound",
        PARCEL,
        P_BOUND,
        None,
        1,  # 0 + 1
        "Sum parcel_count across Customs hold parcel scans where surcharge_cents is not negative.",
    ),
    (
        "bound",
        GRANT,
        G_BOUND,
        G_WINDOW_PARENTS,
        1,  # the step of 29 minutes
        "Among Approved review steps, count those taking fewer than 30 reviewer_minutes; a step of exactly "
        "30 minutes is left out.",
    ),
    (
        "spread",
        PARCEL,
        P_SPREAD,
        None,
        2,  # Harbour 2, Quarry 1, Tannery 0, Foundry 0
        "What is the spread, across depots, of the number of Misrouted parcel scans? Count a depot without "
        "any as 0.",
    ),
    (
        "spread",
        PARCEL,
        P_SPREAD,
        None,
        2,  # Harbour 1, Quarry 2, Tannery 1, Foundry 0
        "Take the number of courier routes with a Delivered parcel scan in each depot. How far apart are "
        "the busiest depot and the quietest one? All four depots count, even with zero.",
    ),
    (
        "spread",
        PARCEL,
        P_SPREAD,
        None,
        2,  # Harbour 2, Quarry 0, Tannery 1, Foundry 0
        "Step 1: total the Damaged parcel scans per depot. Step 2: a depot with no Damaged parcel scan gets "
        "0. Step 3: subtract the smallest depot total from the largest.",
    ),
    (
        "span",
        PARCEL,
        P_SPAN,
        None,
        9,
        "Which is the greatest number of days separating the earliest and the latest Damaged parcel scan of "
        "one courier route? Use only routes that have Damaged scans on 2 or more distinct days.",
    ),
    (
        "span",
        PARCEL,
        P_SPAN,
        None,
        19,  # routes span 19, 27, 20 and 28 days
        "For each courier route, measure the days between its first parcel scan and its last one. Report "
        "the smallest of these numbers.",
    ),
    (
        "span",
        PARCEL,
        P_SPAN,
        None,
        20,
        "Step 1: restrict to Returned parcel scans. Step 2: per courier route, compute last scan_day minus "
        "first scan_day in days. Step 3: keep routes with at least two different scan days. Step 4: output "
        "the maximum.",
    ),
    (
        "parent",
        GRANT,
        G_STEPS,
        G_PARENTS,
        1,  # application 5
        "How many grant applications have no review step at all?",
    ),
    (
        "parent",
        GRANT,
        G_STEPS,
        G_PARENTS,
        1700,  # applications 1 and 3
        "Sum requested_cents over the grant applications that have at least one Approved review step, "
        "counting each application a single time.",
    ),
    (
        "parent",
        GRANT,
        G_STEPS,
        G_PARENTS,
        2,  # Arts 2, Science 2, Heritage 1, Sport 0
        "By funding stream, count the grant applications. Give the highest count minus the lowest count, "
        "where a funding stream without applications counts 0.",
    ),
]
# A third set, written after the reader was widened on the second set and run once: nothing in
# the reader was changed for it afterwards.
HELD = [
    (
        "staged",
        PARCEL,
        P_STAGED,
        None,
        2,  # routes 1, 2, 4 and 5 are left; one Returned scan each in routes 1 and 5
        "Group the parcel scans by courier route and add up surcharge_cents. Throw out any route whose total "
        "is under 500 cents. Across the routes that are left, how many parcel scans are Returned?",
    ),
    (
        "staged",
        GRANT,
        G_STAGED,
        G_STAGED_PARENTS,
        600,  # applications 3 and 5 go forward: 0 and 600
        "Stage one: count the Declined review steps of every grant application. Stage two: only applications "
        "with two or more Declined review steps go forward. Stage three: sum the fee cents of all review "
        "steps of those applications.",
    ),
    (
        "staged",
        PARCEL,
        P_STAGED,
        None,
        1,  # only route 3 holds 10 parcels or more, and it has a Damaged scan
        "Which courier routes have a combined parcel_count of 10 or more? Among them, count the ones with a "
        "Damaged parcel scan.",
    ),
    (
        "window",
        PARCEL,
        P_WINDOW,
        None,
        1249,  # 200 + 40 + 9 + 1000
        "Total surcharge_cents for Delivered parcel scans dated 2024-02-03 or later.",
    ),
    (
        "window",
        PARCEL,
        P_WINDOW,
        None,
        3,  # 2, 3 and 7 February; the scan of 5 February is marked
        "Between 2024-02-02 and 2024-02-07, both dates inclusive, how many parcel scans were not marked for "
        "manual review?",
    ),
    (
        "window",
        GRANT,
        G_WINDOW,
        G_WINDOW_PARENTS,
        6,
        "Ignore every review step before 2 March 2024. How many review steps does that leave?",
    ),
    (
        "bound",
        PARCEL,
        P_BOUND,
        None,
        6,  # counts 5, 4, 5, 3, 3 and 4
        "Number of parcel scans with a parcel_count between 3 and 5 inclusive?",
    ),
    (
        "bound",
        PARCEL,
        P_BOUND,
        None,
        -35,  # -30 - 5
        "Add together the surcharge_cents of every parcel scan whose surcharge_cents is negative.",
    ),
    (
        "bound",
        GRANT,
        G_BOUND,
        G_WINDOW_PARENTS,
        2,  # 45 and 60 minutes
        "How many review steps needed 45 reviewer_minutes or longer?",
    ),
    (
        "spread",
        PARCEL,
        P_SPREAD,
        None,
        3,  # Harbour 3, Quarry 1, Tannery 0, Foundry 0
        "Depot by depot, add up how many parcel scans were Returned. What separates the top depot from the "
        "bottom depot? A depot that has no Returned parcel scan is a 0.",
    ),
    (
        "spread",
        PARCEL,
        P_SPREAD,
        None,
        2,  # Harbour 2, Quarry 0, Tannery 1, Foundry 0
        "Count Damaged parcel scans for each depot, zero included for depots with none, and return the "
        "largest count minus the smallest count.",
    ),
    (
        "spread",
        PARCEL,
        P_SPREAD,
        None,
        6,  # Harbour 6, Quarry 4, Tannery 2, Foundry 0
        "For each depot, how many different courier routes have parcel scans there? Report the range of "
        "those "
        "counts, treating an empty depot as 0.",
    ),
    (
        "span",
        PARCEL,
        P_SPAN,
        None,
        20,
        "Per courier route, how many days lie between the first and the last Returned scan_day? Give the "
        "biggest value, looking only at routes whose Returned parcel scans fall on at least 2 separate days.",
    ),
    (
        "span",
        PARCEL,
        P_SPAN,
        None,
        19,
        "What is the shortest span in days from a courier route's first parcel scan to its last parcel scan?",
    ),
    (
        "span",
        PARCEL,
        P_SPAN,
        None,
        9,
        "Step 1: for each courier route, note the earliest and the latest scan_day among its Damaged parcel "
        "scans. Step 2: subtract the earliest from the latest to get a number of days. Step 3: drop routes "
        "with only one Damaged scan day. Step 4: what is the maximum?",
    ),
    (
        "parent",
        GRANT,
        G_STEPS,
        G_PARENTS,
        15,  # only application 2 has a Declined step, 15 days after its submission
        "How long, at most, does a grant application wait between its submission_day and its first Declined "
        "review step? Answer in days.",
    ),
    (
        "parent",
        GRANT,
        G_STEPS,
        G_PARENTS,
        3300,  # applications 2, 4 and 5
        "Total the requested_cents of grant applications that have no unsigned step.",
    ),
    (
        "parent",
        GRANT,
        G_STEPS,
        G_PARENTS,
        3200,
        "For each funding stream, sum requested cents once per grant application. Streams with no grant "
        "application are 0. What is the largest sum minus the smallest sum?",
    ),
]
CLASSES = ("staged", "window", "bound", "spread", "span", "parent")
SETS = {"first": CASES, "second": LATER, "third": HELD}
# The reach measured through the public calls: exact, refused and drafted wordings per set and
# class. No wording is wrong.
REACH = {
    "first": {
        "staged": (6, 0, 0),
        "window": (4, 0, 0),
        "bound": (4, 0, 0),
        "spread": (3, 0, 0),
        "span": (3, 0, 0),
        "parent": (6, 0, 0),
    },
    "second": {
        "staged": (3, 0, 0),
        "window": (2, 1, 0),
        "bound": (3, 0, 0),
        "spread": (1, 2, 0),
        "span": (3, 0, 0),
        "parent": (3, 0, 0),
    },
    "third": {
        "staged": (0, 2, 1),
        "window": (0, 3, 0),
        "bound": (1, 2, 0),
        "spread": (0, 3, 0),
        "span": (1, 2, 0),
        "parent": (1, 2, 0),
    },
}
EVERY = [case for cases in SETS.values() for case in cases]
IDS = [f"{name}-{case[0]}-{i}" for name, cases in SETS.items() for i, case in enumerate(cases)]


def _reply(**obj) -> dict:
    return payload(compact(obj))


def outcome(case: tuple) -> str:
    """'exact', 'refused', 'draft' or 'wrong' for one wording, through the public calls only."""
    _, r, details, parents, truth, q = case
    body = span_path.request(q, r)
    values = []
    for branch in body["response_schema"]["oneOf"]:
        props = branch.get("properties", {})
        assert "missing" not in props, "these wordings name only data the release holds"
        if "skip" in props:
            continue
        if set(props) == {"plan"}:
            return "draft"
        assert set(props) == {"choice"}
        for identity in props["choice"]["enum"]:
            reply = _reply(choice=identity)
            decided = span_path.decide(q, reply, r)
            chosen = span_path.program(q, reply, r)
            assert (decided.kind == "sql") == (chosen is not None)
            if chosen is not None:
                assert decided.sql == chosen["sql"]
                values.append(execute(chosen["sql"], r, details, parents))
    if not values:
        assert span_path.decide(q, _reply(skip=True), r).kind == "blocked"
        return "refused"
    return "exact" if all(v == truth for v in values) else "wrong"


def reach(cases: list[tuple]) -> dict[str, tuple[int, int, int, int]]:
    """Exact, refused, drafted and wrong wordings per class."""
    out = {}
    for name in CLASSES:
        found = [outcome(case) for case in cases if case[0] == name]
        out[name] = tuple(found.count(kind) for kind in ("exact", "refused", "draft", "wrong"))
    return out


def test_every_class_has_three_wordings_or_more_in_every_set() -> None:
    for cases in SETS.values():
        for name in CLASSES:
            assert sum(1 for case in cases if case[0] == name) >= 3
    assert len({case[5] for case in EVERY}) == len(EVERY)


@pytest.mark.parametrize("case", EVERY, ids=IDS)
def test_a_wording_is_exact_or_refused_and_never_wrong(case: tuple) -> None:
    assert outcome(case) in ("exact", "refused", "draft")


@pytest.mark.parametrize("case", EVERY, ids=IDS)
def test_the_specification_read_means_the_hand_worked_number(case: tuple) -> None:
    """Where the staged reader reads a wording, the specification it read, evaluated directly on
    the rows without the plan or the statement, gives the hand-worked number too."""
    _, r, details, parents, truth, q = case
    found = span_staged.read(q, r)
    if found.stage == "plan":
        assert found.spec is not None
        assert reference(found.spec, r, details, parents) == truth
        assert execute(found.sql, r, details, parents) == truth


@pytest.mark.parametrize("name", list(SETS))
def test_the_reach_per_class_is_the_measured_one_and_nothing_is_wrong(name: str) -> None:
    measured = reach(SETS[name])
    assert all(found[3] == 0 for found in measured.values())
    assert {k: found[:3] for k, found in measured.items()} == REACH[name]
