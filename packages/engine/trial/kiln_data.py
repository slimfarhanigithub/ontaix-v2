"""Synthetic firings supplied independently of the questions and scoring logic."""

from datetime import date, timedelta
from random import Random

SEEDS = (12473, 43867, 95713)
SIZES = (17, 71, 179)

type Firing = tuple[int, int, date, str, int, int]


def rows(seed: int) -> list[Firing]:
    size = SIZES[SEEDS.index(seed)]
    rng = Random(seed)
    ids = Random(seed + 1).sample(range(seed * 2000, seed * 2000 + 2000), 7 * size)
    cases = (
        [(0, "C", 0, 0)],
        [(-1, "P", 12, 735), (-1, "C", 8, 461), (0, "R", 0, 235), (0, "P", 12, 735)],
        [(0, "R", 6, 320), (0, "C", 6, 320), (0, "R", 6, 320)],
        [(-2, "P", 5, 0), (1, "P", 5, 415), (14, "P", 7, 415)],
    )
    result = []
    for i, kiln in enumerate(rng.sample(range(1, size + 1), size)):
        start = date(rng.randrange(2020, 2027), rng.randrange(1, 13), 1)
        if i < len(cases):
            events = cases[i]
        else:
            events = [
                (
                    rng.choice((-2, -1, 0, 1, 2, 7, 31)),
                    rng.choice("PPPCCR"),
                    rng.randrange(41),
                    rng.choice((0, 735, rng.randrange(100, 8001))),
                )
                for _ in range(rng.randint(1, 7))
            ]
        for offset, outcome, pieces, cost in events:
            day = start + timedelta(days=offset)
            result.append((ids.pop(), kiln, day, outcome, pieces, cost))
    rng.shuffle(result)
    return result
