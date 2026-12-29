"""Reproduce the observed Trino arithmetic from synthetic integer counts only."""

from __future__ import annotations

import hashlib
import json
import math
from decimal import ROUND_HALF_UP, Decimal, localcontext

from trial import rental_comparison
from trial.evidence_json import read_object


def _results(hits: int, total: int) -> tuple[int | None, ...]:
    """The last result uses Python integer division independently of Trino."""
    assert 0 <= hits <= total < 2**63
    if not total:
        return (None, None, None, None)
    scaled = hits * 1000
    with localcontext() as ctx:
        ctx.prec = 60
        decimal = (Decimal(scaled) / Decimal(total)).quantize(Decimal("1e-15"), rounding=ROUND_HALF_UP)
    return (
        int(decimal),
        math.floor(1000.0 * hits / total),
        scaled // total if scaled < 2**63 else None,
        scaled // total,
    )


def test_trino_rate_limits_against_independent_integer_floor() -> None:
    path = rental_comparison.FILE.with_name("rate-limits.json")
    text = path.read_text(encoding="utf-8")
    assert (
        hashlib.sha256(text.encode()).hexdigest()
        == "ed07b31233728da1446041828ea68eee6933d9b2f95ae8218b80acea858ae5f5"
    )
    data = read_object(path.name, text)
    rows = data["results"]
    assert len({(row[0], row[1]) for row in rows}) == len(rows) == 111
    for hits, total, *answers in rows:
        assert tuple(answers) == _results(hits, total)
    assert [sum(row[index] != row[-1] for row in rows) for index in (2, 3, 4)] == [3, 10, 14]
    assert data["overflow_error"] == "NUMERIC_VALUE_OUT_OF_RANGE"

    # Three distinct numerators around every interior per-thousand step.
    totals = (10**4, 10**9, 10**12, 10**15, 10**16, 9 * 10**18)
    missing = [0] * 4
    wrong = [0] * 4
    for n, batch in zip(totals, data["boundary"], strict=True):
        assert batch["n"] == n
        values = [_results(n // 1000 * step + offset, n) for step in range(1, 1000) for offset in (-1, 0, 1)]
        for index, (column, digest, errors) in enumerate(
            zip(zip(*values, strict=True), batch["observed_sha256"], batch["errors"], strict=True)
        ):
            raw = json.dumps(column, separators=(",", ":")).encode()
            assert hashlib.sha256(raw).hexdigest() == digest
            unavailable = column.count(None)
            mismatches = sum(x is not None and x != row[-1] for x, row in zip(column, values, strict=True))
            assert errors == [unavailable, mismatches]
            missing[index] += unavailable
            wrong[index] += mismatches
    assert missing == [0, 0, 3225, 0]
    assert wrong == [999, 1218, 0, 0]
