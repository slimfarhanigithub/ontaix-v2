"""Independent exact evaluation of the nine registered domain 40 questions."""

from collections import defaultdict, namedtuple
from datetime import date
from fractions import Fraction

_Session = namedtuple("_Session", "id bike day code minutes cents note station hold")


def answers(rows) -> tuple[int, ...]:
    """Use already scoped rows in release column order.

    Assume unique integer session IDs, ISO calendar days, nonnegative integer
    minutes, signed integer cents and the verified HOLD marker. Notes are unused.
    """
    log = sorted(map(_Session._make, rows), key=lambda s: (s.day, s.id))
    if not log:
        return (0,) * 9

    stations = defaultdict(list)
    bikes = defaultdict(list)
    days = defaultdict(lambda: defaultdict(int))
    closing = date.fromisoformat(log[-1].day)
    week_delta = running = peak = drop = 0
    for s in log:
        stations[s.station].append(s)
        bikes[s.bike].append(s)
        days[s.day][s.station] += s.cents
        if s.code in ("S", "T"):
            age = (closing - date.fromisoformat(s.day)).days
            if age < 14:
                week_delta += s.minutes if age < 7 else -s.minutes
        if s.code != "T":
            running += s.cents
            peak = max(peak, running)
            drop = max(drop, peak - running)

    endpoints = below = pooled = reviewed = 0
    rates = []
    for name, sessions in stations.items():
        hires = [s for s in sessions if s.code == "H"]
        if len(hires) >= 2:
            endpoints += hires[0].cents - hires[-1].cents

        eligible = [s for s in hires if not s.hold]
        minutes = sum(s.minutes for s in eligible)
        if minutes > 0:
            rate = Fraction(sum(s.cents for s in eligible), minutes)
            rates.append((-rate, name))

        if name in ("Forum", "Park"):
            mean = Fraction(sum(s.cents for s in sessions), len(sessions))
            below += sum(s.minutes for s in sessions if s.cents < mean)
            pooled += sum(s.minutes for s in sessions)

        held = [s for s in sessions if s.hold]
        if held:
            reviewed += max(held, key=lambda s: (abs(s.cents), s.minutes, -s.id)).cents

    qualifying = sum(
        sum(s.minutes for s in sessions if s.code == "H") > sum(s.minutes for s in sessions if s.code == "S")
        and sum(s.cents for s in sessions) > 0
        for sessions in bikes.values()
    )
    winner = min(rates)[1] if rates else None
    relocated = sum(s.cents for s in log if s.code == "R" and s.station == winner)
    spread = sum(max(d.values()) - min(d.values()) for d in days.values() if len(d) >= 2)
    percentage = 100 * below // pooled if pooled else 0

    moves = sorted(s.minutes for s in log if s.code == "R")
    allowance = moves[(len(moves) - 1) // 2] if moves else 0
    excess = sum(m - allowance for m in moves if m > allowance)
    return endpoints, week_delta, qualifying, relocated, spread, percentage, reviewed, excess, drop
