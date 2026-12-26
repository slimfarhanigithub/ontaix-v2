"""Deterministic synthetic rows for memory.ops.print_lines."""

from datetime import date, timedelta
from random import Random

SEEDS = (19793, 48527, 82651)
SIZES = (23, 93, 207)
Line = tuple[int, int, date, str, int, int]

# Each inner tuple describes one run, with days relative to 28 February 2024.
_EDGES = (
    ((0, "P", 0, 0),),
    ((1, "V", 0, 0),),
    ((0, "E", 12, 75), (0, "E", 12, 75), (3, "E", 0, 25)),
    ((1, "P", 25, 100), (1, "V", 0, 0), (1, "E", 25, 100), (1, "P", 50, 200), (1, "E", 0, 0)),
    (
        (0, "E", 5, 50),
        (0, "P", 25, 100),
        (1, "E", 0, 0),
        (1, "V", 5, 50),
        (2, "P", 50, 200),
        (2, "E", 10, 100),
        (2, "P", 25, 100),
    ),
    ((2, "P", 15, 0), (2, "P", 15, 0), (4, "V", 0, 0)),
    ((3, "V", 0, 0), (5, "E", 5, 50), (8, "E", 5, 50)),
)


def _random_run(rng: Random) -> list[tuple[int, str, int, int]]:
    count = rng.randint(1, 7)
    days = min(count, rng.choice((1, 1, 2, 2, 3, count)))
    offsets = [0] + sorted(rng.sample(range(1, 16), days - 1))
    # Place extra lines on the boundary days to make ties common.
    boundaries = (0, offsets[-1])
    offsets.extend(rng.choice(boundaries) for _ in range(count - days))
    rng.shuffle(offsets)

    outcomes = rng.choices("PEV", weights=(67, 27, 6), k=count)
    if count >= 5 and rng.randrange(4) == 0:
        outcomes[:5] = "PPEEV"
        rng.shuffle(outcomes)

    run = []
    for offset, outcome in zip(offsets, outcomes, strict=True):
        sheets = rng.choice((0, 5, 10, 25, 50, 100, rng.randint(1, 500)))
        cents = sheets * rng.choice((3, 4, 5, 10)) + rng.choice((0, 0, 0, 25))
        run.append((offset, outcome, sheets, cents))
    return run


def rows(seed: int) -> list[Line]:
    """Return line ID, run ID, printed date, outcome, sheets and line cost in cents."""
    rng = Random(seed)
    size = SIZES[SEEDS.index(seed)]
    run_ids = rng.sample(range(seed * 1000, seed * 1000 + 1000), size)
    line_ids = rng.sample(range(seed * 10000, seed * 10000 + 10000), size * 7)
    result: list[Line] = []
    for index, run_id in enumerate(run_ids):
        if index < len(_EDGES):
            start = date(2024, 2, 28)
            run = list(_EDGES[index])
        else:
            start = date(2023, 1, 1) + timedelta(days=rng.randrange(1080))
            run = _random_run(rng)
        for offset, outcome, sheets, cents in run:
            printed_on = start + timedelta(days=offset)
            result.append((line_ids.pop(), run_id, printed_on, outcome, sheets, cents))
    rng.shuffle(result)
    return result
