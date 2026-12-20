"""Independent Python text controls for exact note comparisons."""

TEXT_CASES = (
    (" ", "\t", "  ", " \t"),
    ("hold", "HOLD ", "Hold", " HOLD"),
    ("caf\u00e9", "cafe\u0301", "cafe", "Caf\u00e9"),
    ("a%b_?", "*?", "aXbZ?", "a%b_!"),
    ("O'Brien\nok", "' OR 1=1 --", "O'Brien ok", "/* ? */; --"),
)


def make_events(k):
    first, second, near_a, near_b = TEXT_CASES[k]
    extras = (None, "", "HOLD", first, second)
    pairs = [
        (1, None),
        (2, ""),
        (3, "HOLD"),
        (4, first),
        (4, first),
        (5, second),
        (6, near_a),
        (6, near_b),
        (7, extras[k]),
        (8, extras[(k + 1) % len(extras)]),
    ]
    return [
        (
            100 * (k + 1) + i,
            entity,
            f"2026-03-{i + k:02d}",
            ("R", "D")[(i + k) % 2],
            (3 * i + k) % 7,
            (-1) ** (i + k) * (37 * i * i + 19 * k + 1),
            note,
            ("Cedar", "Vale")[(i // 2 + k) % 2],
            note == "HOLD",
        )
        for i, (entity, note) in enumerate(pairs, 1)
    ]


def expected_answers(rows, first, second):
    events = [(r[1], r[5], r[6]) for r in rows]
    return {
        "Count events with missing notes": sum(n is None for _, _, n in events),
        "Count events with exactly empty notes": sum(n == "" for _, _, n in events),
        "Count events marked exactly HOLD": sum(n == "HOLD" for _, _, n in events),
        "Count distinct entities with any non-HOLD event, including missing notes": len(
            {e for e, _, n in events if n != "HOLD"}
        ),
        "Total cents for present, nonempty notes other than HOLD": sum(
            c for _, c, n in events if n is not None and n != "" and n != "HOLD"
        ),
        "Count events matching the first literal exactly": sum(n == first for _, _, n in events),
        "Count distinct entities matching either literal exactly": len(
            {e for e, _, n in events if n == first or n == second}
        ),
        "Total cents excluding the second literal, retaining missing notes": sum(
            c for _, c, n in events if n != second
        ),
    }
