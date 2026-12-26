"""Offline cost estimates from the last matched trial. No requests or spending authorization."""

from __future__ import annotations

import json
from decimal import Decimal

from trial import integer_budget, integer_score
from trial.postgres_load import _check

CAP = Decimal("12")
RESERVE = Decimal("0.85")
SERIES = Decimal("10.843443620150")
# Estimated EUR per token at the frozen trial rates, including reasoning in output.
INPUT = Decimal("0.000002187685")
CACHED = Decimal("0.000000218769")
OUTPUT = Decimal("0.000010938426")
FULL = 5000 * INPUT + 1200 * OUTPUT


def _cost(event: dict, *, all_cached: bool = False) -> Decimal:
    n, c, o = (event.get(k) for k in ("input", "cached", "output"))
    if type(n) is not int or type(c) is not int or type(o) is not int:
        raise ValueError("Expected integer token counts")
    _check(0 <= c <= n <= 5000 and 0 < o <= 1200)
    if all_cached:
        c = n
    return (n - c) * INPUT + c * CACHED + o * OUTPUT


def _exposure(events: list[dict]) -> tuple[Decimal, Decimal, Decimal]:
    """Return settled cost, outstanding reservation and peak, including interrupted prefixes."""
    pending = set()
    settled = set()
    paid = peak = Decimal(0)
    for event in events:
        index = event.get("index")
        _check(type(index) is int and index >= 0 and index not in settled)
        if event.get("action") == "start":
            _check(index not in pending and len(pending) < 4)
            pending.add(index)
        else:
            _check(event.get("action") == "end" and index in pending)
            _check(event.get("status") == 200 and event.get("uncertain", False) is False)
            paid += _cost(event)
            pending.remove(index)
            settled.add(index)
        peak = max(peak, paid + len(pending) * FULL)
    return paid, len(pending) * FULL, peak


def estimate() -> dict:
    """Replay historical usage in scheduled order. Future token counts and caching can differ."""
    integer_score.manifest()
    events = list(integer_score.records("calls.jsonl", integer_score.CALLS))
    _, meters = integer_budget.audit(events, peers=False)
    paid, outstanding, peak = _exposure(events)
    _check(not outstanding and Decimal(str(integer_budget.PRIOR)) + paid == SERIES)
    _check(f"{paid:.12f}" == f"{meters['eur']:.12f}" and f"{peak:.12f}" == f"{meters['peak']:.12f}")
    ends = sorted((e for e in events if e["action"] == "end"), key=lambda e: e["index"])
    _check(len(ends) == meters["requests"] == 102)
    first = sum(_cost(e) for e in ends if not e["repeat"])
    cached = sum(_cost(e, all_cached=True) for e in ends)
    available = CAP - SERIES - RESERVE
    # Counterfactual only. Each call would need its full reservation before settlement.
    spent = Decimal(0)
    count = 0
    for end in ends:
        if spent + FULL > available:
            break
        spent += _cost(end)
        count += 1
    return dict(
        basis="integer-holdout",
        cap_eur=str(CAP),
        reserve_eur=str(RESERVE),
        series_eur=str(SERIES),
        available_eur=str(available),
        requests=len(ends),
        first_eur=str(first),
        full_eur=str(paid),
        peak_eur=str(peak),
        per_call_reserve_eur=str(FULL),
        all_cached_eur=str(cached),
        serial_calls=count,
        serial_spent_eur=str(spent),
        serial_next_exposure_eur=str(spent + FULL) if count < len(ends) else None,
        prior_peak_fits=peak <= available,
    )


if __name__ == "__main__":
    print(json.dumps(estimate(), sort_keys=True))
