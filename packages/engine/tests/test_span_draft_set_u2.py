"""Set U2: twenty-four questions on a fact the data does not hold, frozen with their names before
the drafting route ran on them.

The builder of the route wrote them on nine releases, with the names a careful colleague could
use for each absent fact (singular and plural, with and without a qualifying word, plain
synonyms) and no name of a fact the release holds, as the authors of the blind banks are asked
to. The fact is worded in several ways: by its own noun, by a unit and a verb ("how many litres
... did we use"), by the two ends of a span ("from ... to ..."), by an act ("how much did we
spend on ..."), through its holder ("the doctors who ordered"), or by a condition on it ("on the
first attempt").

`FROZEN`, a digest of every key, question and name in order, was recorded before any question
was drafted.
"""

from __future__ import annotations

import hashlib

from tests.test_span_evidence_breadth import Case


def _absent(key: str, release: str, question: str) -> Case:
    return Case(key, release, "absent", question, "")


SET_U2: tuple[Case, ...] = (
    _absent(
        "U2-1",
        "library",
        "How many pages did members read in total from the books they borrowed at Central in 2026?",
    ),
    _absent(
        "U2-2",
        "library",
        (
            "On average, how many days did Returned loans at Hillside stay out, from the day the book "
            "was taken to the day it came back?"
        ),
    ),
    _absent("U2-3", "rental", "How many litres of fuel did the Wharf yard put into hired machines in 2025?"),
    _absent(
        "U2-4",
        "rental",
        "How many kilometres were the machines of Events agreements driven to their sites in 2025?",
    ),
    _absent(
        "U2-5",
        "textile",
        "What was the total weight in kilograms of dye powder the Amber house used in March 2026?",
    ),
    _absent(
        "U2-6",
        "textile",
        (
            "How long, in hours, did each Fixed batch spend drying at Lichen, from the end of fixing "
            "to the moment it was dry, on average?"
        ),
    ),
    _absent(
        "U2-7",
        "maintenance",
        "How many Completed operations at Spindle were carried out on a machine older than ten years?",
    ),
    _absent(
        "U2-8",
        "maintenance",
        (
            "For the work orders of Basin, how many hours passed on average between the call from the "
            "customer and the technician's arrival on site?"
        ),
    ),
    _absent("U2-9", "weather", "How many millimetres of rain fell at the Marsh stations in June 2026?"),
    _absent("U2-10", "weather", "What was the highest wind speed measured at any Ridge station during 2026?"),
    _absent("U2-11", "hotel", "How many guests stayed in the Tower rooms that were inspected in May 2026?"),
    _absent(
        "U2-12",
        "hotel",
        (
            "Across Garden rooms, what was the average number of nights between a guest's check-in "
            "and check-out in 2026?"
        ),
    ),
    _absent(
        "U2-13",
        "freight",
        "How many kilograms did the Held containers of the Baltic lane weigh in 2025?",
    ),
    _absent(
        "U2-14",
        "freight",
        (
            "How many hours did Delivered containers wait at the Quay terminal before they were loaded "
            "onto a ship?"
        ),
    ),
    _absent("U2-15", "clinic", "How many Abnormal tests were ordered by doctors at Riverside?"),
    _absent("U2-16", "clinic", "How many tests were done for patients over 70 years old at Northside?"),
    _absent(
        "U2-17",
        "service",
        (
            "Over the Coast contracts, how much did we spend on travel to reach customers' sites in "
            "2025, in cents?"
        ),
    ),
    _absent("U2-18", "service", "How many Resolved visits at Heron were finished on the first attempt?"),
    _absent(
        "U2-19",
        "parcel",
        "How many centimetres long was the largest parcel scanned at Corby in 2026?",
    ),
    _absent(
        "U2-20",
        "parcel",
        "How many parcels sent by business customers were Delivered at Ashford in April 2026?",
    ),
    _absent(
        "U2-21",
        "library",
        "How much did the library pay to buy the books lent at Station in 2026, in cents?",
    ),
    _absent(
        "U2-22",
        "weather",
        (
            "On average, how many minutes did each Leak check take at Estuary, from opening the "
            "instrument case to closing it?"
        ),
    ),
    _absent("U2-23", "textile", "How many litres of water did Madder use to rinse its batches in 2026?"),
    _absent("U2-24", "hotel", "How much did the Lakeside rooms earn from minibar sales in 2026, in cents?"),
)

REGISTERED: dict[str, tuple[str, ...]] = {
    "U2-1": (
        "pages",
        "page count",
        "page counts",
        "number of pages",
        "pages read",
        "book length",
        "book lengths",
        "length of book",
    ),
    "U2-2": (
        "return day",
        "return days",
        "return date",
        "return dates",
        "day of return",
        "date of return",
        "loan duration",
        "loan durations",
        "loan length",
        "loan lengths",
        "loan period",
        "loan periods",
        "length of loan",
        "days on loan",
        "duration",
    ),
    "U2-3": (
        "fuel",
        "fuel use",
        "fuel used",
        "fuel usage",
        "fuel consumption",
        "fuel volume",
        "fuel volumes",
        "fuel quantity",
        "fuel quantities",
        "fuel added",
        "refuelling",
        "refuelling volume",
    ),
    "U2-4": (
        "distance",
        "distances",
        "distance driven",
        "distance travelled",
        "delivery distance",
        "delivery distances",
        "transport distance",
        "transport distances",
        "kilometres driven",
        "mileage",
        "travel distance",
        "site distance",
    ),
    "U2-5": (
        "dye powder",
        "dye powder weight",
        "dye weight",
        "dye quantity",
        "dye quantities",
        "dye used",
        "dye usage",
        "dye consumption",
        "amount of dye",
        "dye amount",
        "dye amounts",
        "powder weight",
    ),
    "U2-6": (
        "drying time",
        "drying times",
        "drying duration",
        "drying durations",
        "drying period",
        "drying periods",
        "time drying",
        "hours drying",
        "dry time",
        "drying",
    ),
    "U2-7": (
        "machine age",
        "machine ages",
        "age of machine",
        "age of the machine",
        "age",
        "machine year",
        "year of manufacture",
        "manufacture date",
        "build year",
        "machine build date",
        "commissioning date",
    ),
    "U2-8": (
        "response time",
        "response times",
        "arrival time",
        "arrival times",
        "time of arrival",
        "technician arrival time",
        "waiting time",
        "waiting times",
        "wait time",
        "time to arrival",
        "response duration",
    ),
    "U2-9": (
        "rainfall",
        "rain",
        "rainfall amount",
        "rainfall amounts",
        "precipitation",
        "rain amount",
        "rain gauge reading",
        "rain measurement",
        "rain measurements",
        "rainfall total",
        "amount of rain",
    ),
    "U2-10": (
        "wind speed",
        "wind speeds",
        "wind",
        "speed of wind",
        "wind measurement",
        "wind measurements",
        "gust speed",
        "wind gust",
    ),
    "U2-11": (
        "guests",
        "guest",
        "guest count",
        "guest counts",
        "number of guests",
        "occupancy",
        "occupants",
        "guest numbers",
        "stays",
        "hotel guests",
    ),
    "U2-12": (
        "length of stay",
        "lengths of stay",
        "stay length",
        "stay lengths",
        "stay duration",
        "stay durations",
        "nights",
        "number of nights",
        "nights stayed",
        "duration of stay",
        "check in date",
        "check out date",
    ),
    "U2-13": (
        "weight",
        "weights",
        "container weight",
        "container weights",
        "cargo weight",
        "cargo weights",
        "gross weight",
        "load weight",
        "mass",
        "tonnage",
        "weight of container",
    ),
    "U2-14": (
        "waiting time",
        "waiting times",
        "wait time",
        "wait times",
        "dwell time",
        "dwell times",
        "time waiting",
        "hours waiting",
        "time at terminal",
        "terminal dwell time",
        "quay time",
    ),
    "U2-15": (
        "doctor",
        "doctors",
        "ordering doctor",
        "ordering doctors",
        "physician",
        "physicians",
        "ordering physician",
        "referring doctor",
        "requesting doctor",
        "clinician",
        "clinicians",
        "prescriber",
    ),
    "U2-16": (
        "age",
        "ages",
        "patient age",
        "patient ages",
        "age of patient",
        "date of birth",
        "birth date",
        "birthdate",
        "year of birth",
        "patient date of birth",
    ),
    "U2-17": (
        "travel cost",
        "travel costs",
        "travel expense",
        "travel expenses",
        "travel spend",
        "travel spending",
        "cost of travel",
        "travel",
        "mileage cost",
        "travel charge",
        "travel charges",
    ),
    "U2-18": (
        "first attempt",
        "first attempts",
        "attempt",
        "attempts",
        "attempt number",
        "number of attempts",
        "first time fix",
        "first visit fix",
        "fix on first visit",
        "repeat visit",
        "repeat visits",
    ),
    "U2-19": (
        "length",
        "lengths",
        "parcel length",
        "parcel lengths",
        "size",
        "sizes",
        "parcel size",
        "parcel sizes",
        "dimensions",
        "parcel dimensions",
        "dimension",
    ),
    "U2-20": (
        "sender type",
        "sender types",
        "customer type",
        "customer types",
        "type of customer",
        "type of sender",
        "business customer",
        "business customers",
        "sender",
        "senders",
        "customer category",
        "account type",
    ),
    "U2-21": (
        "purchase price",
        "purchase prices",
        "book price",
        "book prices",
        "price",
        "prices",
        "purchase cost",
        "purchase costs",
        "book cost",
        "book costs",
        "cost of books",
        "acquisition cost",
        "acquisition costs",
    ),
    "U2-22": (
        "check duration",
        "check durations",
        "duration",
        "durations",
        "check time",
        "check times",
        "time taken",
        "time spent",
        "inspection time",
        "check length",
        "length of check",
    ),
    "U2-23": (
        "water",
        "water use",
        "water usage",
        "water used",
        "water consumption",
        "water volume",
        "water volumes",
        "rinse water",
        "amount of water",
        "water quantity",
    ),
    "U2-24": (
        "minibar sales",
        "minibar sale",
        "minibar revenue",
        "minibar revenues",
        "minibar income",
        "minibar takings",
        "minibar spend",
        "minibar charges",
        "minibar charge",
        "minibar",
    ),
}

FROZEN = "8dc91971e79dc9f8df3b9a9e4ccc9f0c2543dd48e909d91af92346d28342a063"


def frozen() -> str:
    digest = hashlib.sha256()
    for case in SET_U2:
        for part in (case.key, case.question, *REGISTERED[case.key]):
            digest.update((part + "\x00").encode("utf-8"))
    return digest.hexdigest()


def test_set_u2_holds_twenty_four_absent_facts_with_their_names() -> None:
    assert len(SET_U2) == 24 and len({c.key for c in SET_U2}) == 24
    assert len({c.question for c in SET_U2}) == 24
    assert all(c.kind == "absent" and not c.reference for c in SET_U2)
    assert sorted(REGISTERED) == sorted(c.key for c in SET_U2)
    for names in REGISTERED.values():
        assert names and len(set(names)) == len(names)
        assert all(n == n.strip() and not any(ch.isdigit() for ch in n) for n in names)


def test_set_u2_is_the_set_that_was_frozen() -> None:
    assert frozen() == FROZEN
