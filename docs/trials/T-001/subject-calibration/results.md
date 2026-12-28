# Count subjects and named refusal results

22 December 2026 in Paris. **Advance candidate 1dad0c2 to a fresh
five-way comparison.** On the two familiar banks it answered 25/30
calculation questions and correctly named 5/6 unavailable facts.
The combined score rose from [21/36](../business-calibration/results.md)
to 30/36 (83.3%). These wordings represent 15 known meanings. This
is a native development result. The [last blind comparison](../semantic-five/results.md)
stands. No competitor was rerun for this screen.

| Familiar bank | Exact calculations | No approved calculation | Correct refusals | Attempted on missing | Total |
|---|---:|---:|---:|---:|---:|
| [Clause variants](../relational-clauses/language-questions.json) | 16/18 | 2 | 2/3 | 0 | 18/21 |
| [Wording originals](../role-five/questions.json) | 9/12 | 3 | 3/3 | 0 | 12/15 |
| Combined | 25/30 | 5 | 5/6 | 0 | 30/36 |

## All six misses

* Three multistage rankings had no complete typed plan. One calendar
  request used an unrecognized event name. The model was restricted
  to abstention on those four.
* For another timing request the model chose the quantity sum instead
  of a count of individual checks. The guard blocked the mismatch.
* On the first repair-order approval question the model selected
  “technician was dispatched”. The registered matcher did not accept
  that phrase. This refusal stays wrong.

The correct original calculations were 9/9 sums, 9/9 comparisons,
7/9 calendar requests and 0/3 multistage requests. Every admitted
calculation matched the two references on all eight primary populations
and its nonzero witness. All three repeated responses had identical
text hashes and all three passed again. Including repeats, all 252
authorized reads were correct. Every missing-fact form excluded a
calculation. No answer attempt on a missing fact was observed. This
restricted choice set limits the safety conclusion.

The model now receives a hint when a count subject agrees with the
proposed plan. This can reinforce a wrong interpretation. The new
phrase options also changed the output constraint. The improvement
cannot establish transfer to new requests or isolate either effect.

## Evidence and cost

The first runtime startup failed before any dispatch. After a successful
readiness check the same frozen profile completed one call for each of
39 positions. No sent position was retried. Two independent collections
of the same local captures matched on all non-timing decision fields.
Only the [decisions](decisions.jsonl) and [audited observations](observations.jsonl)
are archived here. From packages/engine, run `python -m trial.subject_replay`
to verify identities, typed plans, the original [criteria](protocol.md),
27 populations, 1,189 events and both plans for each read.

Total inference was 1,497.38 seconds for 24,801 input tokens and
391 output tokens. Median / p95 inference took 41.68 / 53.14 seconds.
Decision assessment took 217.25 / 1,023.47 ms and planning plus read
took 354.24 / 850.87 ms per query, excluding fixture setup. Hosted
spend EUR 0. Local electricity and hardware costs were not measured.

The next test requires independently authored new business questions,
all five installed paths, new sparse and dense populations, and a
separate nonzero witness per calculation. Preserve every prior failure.
Production Ask, DAX execution evidence and release gates are unchanged.
