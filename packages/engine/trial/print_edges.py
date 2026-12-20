"""Additional targeted inputs, kept separate from the registered populations."""

from datetime import date

from trial.press_data import Line

CASES = {90001: 4545, 90002: 313, 90003: 0}


def edge_rows(seed: int) -> list[Line]:
    # Each run gets one or two passes. Add two errors per numerator run,
    # then one Void per numerator run. Both rates have the same exact fraction.
    if seed == 90003:
        return [(1, 1, date(2024, 2, 29), "V", 5, 15)]
    if seed not in CASES:
        raise ValueError("Unknown boundary case.")
    n, d = (5, 11) if seed == 90001 else (1, 32)
    result = []
    for run in range(d):
        codes = "P" + ("P" if run < d - 2 * n else "") + ("EEV" if run < n else "")
        for code in codes:
            result.append((len(result) + 1, run + 1, date(2024, 2, 29), code, 5, 15))
    return result
