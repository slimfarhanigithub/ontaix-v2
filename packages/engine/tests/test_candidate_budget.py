"""Historical costs and counterfactual reservations using archived events only."""

import json
from decimal import Decimal

import pytest

from trial.candidate_budget import _exposure, estimate


def test_last_matched_trial_does_not_fit_outside_the_confirmation_reserve():
    result = estimate()
    assert json.loads(json.dumps(result)) == dict(
        basis="integer-holdout",
        cap_eur="12",
        reserve_eur="0.85",
        series_eur="10.843443620150",
        available_eur="0.306556379850",
        requests=102,
        first_eur="0.508824926512",
        full_eur="0.542517909253",
        peak_eur="0.575144166272",
        per_call_reserve_eur="0.024064536200",
        all_cached_eur="0.311951938905",
        serial_calls=54,
        serial_spent_eur="0.286564870771",
        serial_next_exposure_eur="0.310629406971",
        prior_peak_fits=False,
    )
    available = Decimal(result["available_eur"])
    assert Decimal(result["serial_spent_eur"]) <= available < Decimal(result["serial_next_exposure_eur"])
    assert available < Decimal(result["all_cached_eur"]) < Decimal(result["full_eur"])


START = dict(action="start", index=0)
END = dict(action="end", index=0, status=200, input=10, cached=1, output=3)


def test_interrupted_ledger_keeps_full_reservations_including_after_out_of_order_settlement():
    starts = [dict(START, index=i) for i in range(4)]
    partial = [*starts, dict(END, index=2)]
    paid = Decimal("0.000052723212")
    full = Decimal("0.024064536200")
    assert _exposure(starts) == (0, 4 * full, 4 * full)
    assert _exposure(partial) == (paid, 3 * full, 4 * full)
    assert _exposure([*partial, dict(START, index=4)]) == (paid, 4 * full, paid + 4 * full)


@pytest.mark.parametrize(
    "events",
    [
        [END],
        [START, START],
        [START, END, END],
        [START, END, START],
        [dict(START, index=False)],
        [dict(START, index=-1)],
        [dict(START, index=i) for i in range(5)],
        [START, dict(END, action="unknown")],
        [START, dict(END, index=1)],
        [START, dict(END, uncertain=True)],
        [START, dict(END, uncertain=None)],
        [START, dict(END, status=500)],
        [START, dict(END, input=5001)],
        [START, dict(END, output=0)],
        [START, dict(END, output=1201)],
        [START, dict(END, output=True)],
        [START, dict(END, cached=-1)],
        [START, dict(END, cached=11)],
        [START, dict(END, cached=None)],
    ],
)
def test_malformed_ledger_cannot_establish_spend(events):
    with pytest.raises(ValueError):
        _exposure(events)
