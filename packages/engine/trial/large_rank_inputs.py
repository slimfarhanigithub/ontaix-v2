"""Raw kiln, consignment and bicycle populations for wide group totals."""

from datetime import date, timedelta
from functools import partial
from random import Random

EXTRA = range(170, 182)
_LIMIT = 2**63 - 1
_AREAS = {
    38: ("Alto", "Indigo", "Snow", "Violet"),
    39: ("Sable", "Spruce", "Thistle"),
    40: ("Atrium", "Forum", "Market", "Old Mill", "Park"),
}
_EXCLUDED = {38: "Cobalt", 39: "Calder", 40: "Museum"}
_NOTES = {38: ("logged", " \t"), 39: ("HOLD ", "checked\nHOLD\nsealed"), 40: ("HOLD ", "HOLD")}


def _parts(value: int) -> list[int]:
    """Split an intended total into signed event amounts."""
    whole, rest = divmod(abs(value), _LIMIT)
    pieces = [_LIMIT] * whole + ([rest] if rest else [])
    return [(-x if value < 0 else x) for x in pieces] or [0]


def _components(d: int, s: int, area: int) -> tuple[int, int]:
    # Place the close pair at different ends of the alphabetical order.
    i = area - (len(_AREAS[d]) - 2 if s == 179 else 0)
    u = _LIMIT + 313
    if i not in (0, 1):
        return (0 if d == 38 else -(2 * u + area)), u - area
    if s == 170:
        # Adjacent fractions just below one half.
        return u + i, 2 * (u + i) + 1
    if s == 171:
        return (u + i) * (-1 if d == 40 else 1), 2 * (u + i) - 1
    if s == 172:
        # Equal ratios from unequal totals.
        return (i + 1) * u * (-1 if d == 40 else 1), (i + 1) * 2 * u
    if s == 173:
        if d == 40:
            return (1 if i == 0 else -1) * (u + i), i + 1
        return u + i, u + 2 * i + 1
    if s == 174:
        return 2 + i, 3 + i
    if s == 175:
        return 1, u + 1 - i
    if s == 176:
        return 2 * u - i, 11 if d == 40 else 2 * u + 300
    if s == 177:
        return 2 + i, 7
    if s == 178:
        if i == 0:
            return (0 if d == 38 else u), 0
        return 53, 79
    if s == 179:
        return (3 if d == 40 else 1) * (u + i) - 1, u + i
    if d == 38 and s == 180:
        # Distinguish the two leading reports even at small quantities.
        return 17 + i, 23 + 2 * i
    return 17 + i, 23 + i


def _kiln(add, s, area):
    rejected, total = _components(38, s, area)
    for quantity in _parts(rejected):
        add("R", quantity, 0)
    for quantity in _parts(total - rejected):
        add("G", quantity, 0)
    # Fired and dried steps carry the independent reporting amounts.
    if s == 174:
        for cents in (_LIMIT, _LIMIT, -_LIMIT, -_LIMIT + area + 1):
            add("F", 0, cents)
    else:
        sign = -1 if s == 173 and area % 2 else 1
        add("F", 0, sign * _LIMIT)
        add("D", 0, sign * (_LIMIT - s - area))
    for _ in range(area + 1):
        add("W", 0, 0, marked=True)
    if s == 177:
        # Blank logs contribute to the full group but not the clear subset.
        add("R" if area == 0 else "G", _LIMIT, 0, marked=True)


def _quay(add, s, area):
    # Equal-sized groups put one-cent differences above the BIGINT boundary.
    sign = -1 if s == 171 or (s == 173 and area % 2) else 1
    cents = [sign * _LIMIT, sign * _LIMIT, s - 165 - area, 0, 0, 0]
    if s == 172:
        cents = [_LIMIT, _LIMIT - 1, 0, 0, 0, 0]
    elif s == 174:
        cents = [_LIMIT, _LIMIT, -_LIMIT, 1 - _LIMIT, -area, 0]
    elif s == 175:
        # Different group sizes with the same integral part.
        cents = [_LIMIT // 2] * (5 + area)
        cents[0] += 1
    elif s == 176:
        cents = [-_LIMIT, -_LIMIT, -_LIMIT, area - 4, 0, 0]
    elif s == 179:
        cents = [_LIMIT, _LIMIT, _LIMIT, 0, 0, 1 - abs(area - 1)]
    elif s == 180:
        cents = [-_LIMIT, -_LIMIT, _LIMIT, _LIMIT, 1, -2 * area]
    first = 10 if s == 172 else 10 + (s + area) % 4
    second = 11 + area if s == 172 else 10 + (s + 3) % 4
    q = 0 if s == 178 and area == 0 else _LIMIT
    other = q if s == 172 or not q else q - 1 - area
    add("A", q, cents[0], member=first)
    add("L", q, cents[1], member=first, marked=s == 177)
    add("A", q, cents[2], member=second)
    add("L", other, cents[3], member=second)
    add("I", 37 + area + s, cents[4], member=14, marked=True)
    if s == 179:
        add("I", _LIMIT, 0, member=14, marked=True)
    for charge in cents[5:]:
        add("R", 0, charge, member=second, marked=True)


def _station(add, s, area):
    cents, quantity = _components(40, s, area)
    for part in _parts(quantity):
        add("H", part, 0)
    # A zero-duration hire can still carry a signed balance.
    charges = [_LIMIT, _LIMIT, -_LIMIT, -_LIMIT + cents] if s == 174 and area < 2 else _parts(cents)
    for charge in charges:
        add("H", 0, charge)
    if s == 180:
        # Give the conditional count its own pair of adjacent fractions.
        units = (area + 1) * (_LIMIT + 313) + 1 - quantity
        if area >= 2:
            units += _LIMIT
        for q in _parts(units):
            add("H", q, 1, marked=True)
    else:
        add("H", 1, _LIMIT - area, marked=True)
        add("H", 1, _LIMIT - area - 11, marked=True)
    for _ in range(area + 1):
        add("S", 0, 0)
    report = (1 if area % 2 == 0 else -1) * (s + 13 * area)
    for i in range(area + 1):
        add("R", 0, report if i == 0 else 0, marked=i == 0 and area % 2 == 0)
    if s == 176:
        add("R", 0, _LIMIT if report > 0 else -_LIMIT)


def population(d: int, s: int) -> tuple[list[tuple], list[tuple]]:
    """Return unfiltered rows, including one excluded location in each domain."""
    if d not in _AREAS or s not in EXTRA:
        raise ValueError("Unregistered ranking population")
    rng = Random(8599 * d + s)
    rows = []
    parents = []
    if d == 39:
        districts = ("Canal", "Delta", "North Shore", "Upland")
        # Equal retainers on different parents, a visible empty parent and an excluded district.
        for i, amount in enumerate((_LIMIT - 1, _LIMIT - 1, 17 - _LIMIT, 79, -41, 101)):
            parents.append((10 + i, "2024-01-30", amount, districts[i % 4]))
        parents.append((801, "2024-01-30", _LIMIT, "Western"))

    def emit(site, code, units, cents, marked=False, member=10):
        day = date(2024, 2, 29) + timedelta(days=rng.randint(-2, 2))
        note = _NOTES[d][marked]
        rows.append((len(rows) + 1, member, day.isoformat(), code, units, cents, note, site, marked))

    for i, area in enumerate(_AREAS[d]):
        add = partial(emit, area)
        {38: _kiln, 39: _quay, 40: _station}[d](add, s, i)
        if s == 181:
            for _ in range(65):
                add(
                    rng.choice({38: "RGW", 39: "ALR", 40: "HST"}[d]),
                    rng.choice((0, _LIMIT, rng.randint(1, 300))),
                    rng.randint(-_LIMIT, _LIMIT),
                    marked=bool(rng.randrange(2)),
                    member=rng.randrange(10, 15),
                )
    hidden = _EXCLUDED[d]
    emit(hidden, {38: "R", 39: "A", 40: "H"}[d], 1 if d == 40 else _LIMIT, _LIMIT)
    emit(hidden, {38: "F", 39: "I", 40: "R"}[d], 0 if d == 38 else _LIMIT, _LIMIT, marked=True)
    if d == 39:
        emit("Sable", "L", _LIMIT, _LIMIT, member=801)
        emit("Spruce", "A", _LIMIT, _LIMIT, member=999)
    rng.shuffle(parents)
    rng.shuffle(rows)
    return parents, rows
