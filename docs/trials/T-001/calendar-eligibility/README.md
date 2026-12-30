# Which days can win a rolling comparison

21 December 2026 in Paris. The [registered exercise](protocol.md)
tests three explicit choices about the dates eligible to win.
All dates in a group are observed event dates. The rolling
interval includes the end date. A day without a scoring event
can still have a reportable adjustment.

| Eligibility | Candidate end dates |
| --- | --- |
| observed | Every date seen in that group |
| events | Dates whose window includes a scoring row, even if the score is zero |
| positive | Dates whose total score is above zero |

The [opt-in compiler](../../../../packages/engine/ontaix_engine/analytics/eligible_window.py)
requires a choice for the new entry point. The original interface
still uses all observed dates. Its SQL matched the observed option
for all 12 operations. The two narrower options apply after the
window totals and before ranking. They preserve all contributing
rows, including reporting rows outside the scoring subset.

## Seven earlier mistakes

The [four-domain regression](../wide-transfer/README.md) retained
seven wrong figures on 34-05. The question asks for every event
date and also says to skip idle hubs. The activity measure is
ambiguous. The registered answer uses all observed dates.
Native and LlamaIndex required a scoring event. LangChain required
a positive score. Applying these rules reproduced all 81 of
their earlier numbers over 27 populations, including all errors.

| Seed | All observed | Scoring event | Positive score |
| --- | ---: | ---: | ---: |
| 2 | −7 | −15 | −2 |
| 7 | −73 | −73 | 0 |
| 8 | −36 | 0 | 0 |

All rules agreed on the remaining 24 populations. No archived
filter was removed, no original score changed and no new model
chose an interpretation.

## Independent inputs

Three releases and 12 new populations per release supplied 3,111
visible events. Four plans per release cover minimum and maximum
scores, both tie directions, sites and entities, signed totals,
counts and quantities. A Python enumeration and an independently
written [SQLite reference](../../../../packages/engine/trial/rolling_oracle.py)
agreed on all 432 new targets.

Of 144 new combinations of operation and input, requiring an event
changed 53 answers relative to all observed days. Requiring a
positive score changed 69. The two restrictions differed in 36
cases. The new volume plans did not distinguish those two
restrictions. The earlier hub data and the other measures did.

## Verification

All 513 exact controls passed on the first attempt. The archive has
2,299 distinct events over 63 scoped populations. There were no
failed plans, execution errors, invalid results or wrong figures
in the authored comparisons.

The [archive](controls.jsonl) records the scoped setup, verification
of visible rows, validation, distributed plans and answer reads.
The [full results](results.json) include every target and observed
value. All timings below refer to answer reads on isolated Trino
484. They exclude setup, planning and model time.

Median read time was 72 ms and p95 was 191 ms. The isolated
coordinator stopped.

Provider calls and cost were zero. There were no unavailable
or repeated requests in this authored study. The trial does
not measure model selection or change ordinary Ask.

Run from packages/engine.

```powershell
.venv/Scripts/python -B -m trial.rolling_policy_replay
.venv/Scripts/python -B -m pytest -q tests/test_eligible_window.py tests/test_rolling_policy_study.py tests/test_rolling_policy_replay.py tests/test_rolling_eligibility.py tests/test_rolling_inputs.py tests/test_rolling_oracle.py
```
