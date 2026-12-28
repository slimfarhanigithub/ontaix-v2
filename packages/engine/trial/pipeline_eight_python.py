"""Plain Python reference answers for the four numeric questions of businesses 54, 55 and 56."""

from collections import defaultdict
from datetime import date, timedelta
from fractions import Fraction

# Positions of the fields of a detail row.
_ENTITY = 1
_DAY = 2
_CODE = 3
_QUANTITY = 4
_CENTS = 5
_PLACE = 7

# Positions of the fields of a booking row.
_BOOKING_ID = 0
_BOOKING_DAY = 1
_DEPOSIT = 2
_DISTRICT = 3

_DISTRICTS = ("North Bank", "Old Town", "Riverside", "Harbour")


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the whole-number answer of question `index` of business `domain` on `visible`."""
    handlers = {
        (54, 0): _hive_q_treatment_gap,
        (54, 1): _hive_clover_above_heather,
        (54, 2): _hive_span_sum,
        (54, 3): _hive_sage_above_mean,
        (55, 0): _catering_deposits_of_large_bookings,
        (55, 1): _catering_districts_above_mean,
        (55, 2): _catering_same_month_services,
        (55, 3): _catering_harbour_above_saffron,
        (56, 0): _ferry_shingle_max_fare,
        (56, 1): _ferry_vessels_above_mean,
        (56, 2): _ferry_saltmarsh_last_thirty_days,
        (56, 3): _ferry_above_delayed_mean,
    }
    handler = handlers.get((domain, index))
    if handler is None:
        raise ValueError(f"unknown question: domain {domain}, index {index}")
    return int(handler(visible))


def _hive_q_treatment_gap(visible: tuple[list[tuple], ...]) -> int:
    """Max minus min treatment cents of Queenless rows in Clover or Linden with at least 6 frames."""
    (details,) = visible
    cents = [
        row[_CENTS]
        for row in details
        if row[_PLACE] in ("Clover", "Linden") and row[_CODE] == "Q" and row[_QUANTITY] >= 6
    ]
    if not cents:
        return 0
    return max(cents) - min(cents)


def _hive_clover_above_heather(visible: tuple[list[tuple], ...]) -> int:
    """Count hives seen in Clover and Heather whose exact Clover frame mean exceeds the Heather one."""
    (details,) = visible
    frames: dict[tuple[int, str], list[int]] = defaultdict(list)
    for row in details:
        if row[_PLACE] in ("Clover", "Heather"):
            frames[(row[_ENTITY], row[_PLACE])].append(row[_QUANTITY])
    hives = {hive for hive, _ in frames}
    count = 0
    for hive in hives:
        clover = frames.get((hive, "Clover"))
        heather = frames.get((hive, "Heather"))
        if clover and heather and _mean(clover) > _mean(heather):
            count += 1
    return count


def _hive_span_sum(visible: tuple[list[tuple], ...]) -> int:
    """Sum over hives of the days between the first and the last inspection day."""
    (details,) = visible
    days: dict[int, list[date]] = defaultdict(list)
    for row in details:
        days[row[_ENTITY]].append(date.fromisoformat(row[_DAY]))
    return sum((max(hive_days) - min(hive_days)).days for hive_days in days.values())


def _hive_sage_above_mean(visible: tuple[list[tuple], ...]) -> int:
    """Count Sage rows whose frame count is strictly above the exact Sage mean."""
    (details,) = visible
    frames = [row[_QUANTITY] for row in details if row[_PLACE] == "Sage"]
    if not frames:
        return 0
    mean = _mean(frames)
    return sum(1 for value in frames if value > mean)


def _catering_deposits_of_large_bookings(visible: tuple[list[tuple], ...]) -> int:
    """Sum the deposits of bookings whose Served guests total at least 100, each booking once."""
    parents, details = visible
    guests: dict[int, int] = defaultdict(int)
    for row in details:
        if row[_CODE] == "S":
            guests[row[_ENTITY]] += row[_QUANTITY]
    return sum(
        booking[_DEPOSIT]
        for booking in parents
        if booking[_BOOKING_ID] in guests and guests[booking[_BOOKING_ID]] >= 100
    )


def _catering_districts_above_mean(visible: tuple[list[tuple], ...]) -> int:
    """Count districts whose exact mean deposit is strictly above the mean over all bookings."""
    parents, _ = visible
    if not parents:
        return 0
    overall = _mean([booking[_DEPOSIT] for booking in parents])
    count = 0
    for district in _DISTRICTS:
        deposits = [booking[_DEPOSIT] for booking in parents if booking[_DISTRICT] == district]
        if deposits and _mean(deposits) > overall:
            count += 1
    return count


def _catering_same_month_services(visible: tuple[list[tuple], ...]) -> int:
    """Count non-Voided services held in the same year and month as the day their booking was made."""
    parents, details = visible
    booking_days = {booking[_BOOKING_ID]: date.fromisoformat(booking[_BOOKING_DAY]) for booking in parents}
    count = 0
    for row in details:
        if row[_CODE] not in ("K", "P", "S", "F"):
            continue
        booked = booking_days.get(row[_ENTITY])
        if booked is None:
            continue
        served = date.fromisoformat(row[_DAY])
        if (served.year, served.month) == (booked.year, booked.month):
            count += 1
    return count


def _catering_harbour_above_saffron(visible: tuple[list[tuple], ...]) -> int:
    """Count Served services of Harbour bookings with an invoice above the exact Saffron Served mean."""
    parents, details = visible
    saffron = [row[_CENTS] for row in details if row[_PLACE] == "Saffron" and row[_CODE] == "S"]
    if not saffron:
        return 0
    mean = _mean(saffron)
    harbour = {booking[_BOOKING_ID] for booking in parents if booking[_DISTRICT] == "Harbour"}
    return sum(1 for row in details if row[_CODE] == "S" and row[_ENTITY] in harbour and row[_CENTS] > mean)


def _ferry_shingle_max_fare(visible: tuple[list[tuple], ...]) -> int:
    """Highest single fare of non-Cancelled Shingle crossings carrying 5 to 40 vehicles inclusive."""
    (details,) = visible
    fares = [
        row[_CENTS]
        for row in details
        if row[_PLACE] == "Shingle" and row[_CODE] != "X" and 5 <= row[_QUANTITY] <= 40
    ]
    return max(fares) if fares else 0


def _ferry_vessels_above_mean(visible: tuple[list[tuple], ...]) -> int:
    """Count vessels whose fare total is strictly above the exact mean of the vessel totals."""
    (details,) = visible
    totals: dict[int, int] = defaultdict(int)
    for row in details:
        totals[row[_ENTITY]] += row[_CENTS]
    if not totals:
        return 0
    mean = _mean(list(totals.values()))
    return sum(1 for total in totals.values() if total > mean)


def _ferry_saltmarsh_last_thirty_days(visible: tuple[list[tuple], ...]) -> int:
    """Sum non-Cancelled Saltmarsh fares over the 30 days ending on the latest crossing day."""
    (details,) = visible
    if not details:
        return 0
    latest = max(date.fromisoformat(row[_DAY]) for row in details)
    first = latest - timedelta(days=29)
    return sum(
        row[_CENTS]
        for row in details
        if row[_PLACE] == "Saltmarsh"
        and row[_CODE] != "X"
        and first <= date.fromisoformat(row[_DAY]) <= latest
    )


def _ferry_above_delayed_mean(visible: tuple[list[tuple], ...]) -> int:
    """Count crossings of any status whose fare is strictly above the exact mean fare of Delayed ones."""
    (details,) = visible
    delayed = [row[_CENTS] for row in details if row[_CODE] == "L"]
    if not delayed:
        return 0
    mean = _mean(delayed)
    return sum(1 for row in details if row[_CENTS] > mean)


def _mean(values: list[int]) -> Fraction:
    """Exact arithmetic mean of a non-empty list of integers."""
    return Fraction(sum(values), len(values))
