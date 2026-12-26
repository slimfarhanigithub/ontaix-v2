# Exact percentages for a projected indicator

The [earlier controls](../empty-percentages/README.md) left five
wrong percentages across six retained SQL drafts. Four came from
averaging an already scaled decimal and one from a floating-point
average. The relevant column is a minimum or maximum of binary values.
The two forms need the same calculation once that property is proven.

## Compiler boundary

The [optional compiler](../../../../packages/engine/ontaix_engine/analytics/projected_percentages.py)
traces a single column through one derived table or a named common
table expression. A minimum or maximum of a complete binary CASE
expression produces zero, one or null. Joins at the outer level,
renamed output lists, ambiguous projections, other measures and
unknown scales cannot establish the same property.

For a whole percent or basis-point share, count the ones and divide
by the count of **non-null indicators**. This follows the documented
[aggregate semantics](https://trino.io/docs/current/functions/aggregate.html)
of AVG. An empty aggregate can return null. Counting all rows could
change the answer. Preserve any outer zero fallback. Reuse the
integer quotient and remainder calculation to round only once.

The candidate is available as `draft_projected_report`. It keeps
the concise drafting guide, entity ranking, the earlier percentage
correction and a single attempt. The caller must enforce the same
released metadata, scope, query checks and plan validation before
reading any data. Ordinary Ask and frozen trials remain unchanged.

## Procedure

The [study](../../../../packages/engine/trial/projected_study.py)
includes all first and repeat proposals for the previously seen
question 34-04. The first 31 populations reproduce the earlier
boundary study. Eight more populations add 4,383 visible rows,
including 29, 57, 113 and 199 qualifying parcels among 200, and
two qualifying parcels among 399, 400 or 401. Hidden rows test
both directions of a change in eligibility. There are 9,796 visible
rows in total. The populations are correlated tests of one question.

The original references compute the percentage in Python and SQLite.
The additional generator counts and an independent set calculation
over projected annotations also check the basis-point variants.
The [replay](../../../../packages/engine/trial/projected_replay.py)
pins the statements, populations and targets before the Trino reads.
Original and revised SQL share the same tables, permissions, plan
checks and integer-cell scoring. One wrong figure is a failure.
Both scale variants are authored tests, separate from the six
retained proposals.

## Results

All six retained drafts passed on all 39 populations with the
candidate. This means **234 correct checks of one known question**.
Only two SQL statements changed from the earlier compiler.
They had nine wrong figures before correction. Four of those misses
came from the eight additional populations.

| Statement | Previous correct of 39 | Candidate correct of 39 |
| --- | ---: | ---: |
| Native first | 39 | 39 |
| Native repeat | 39 | 39 |
| LangChain first | 34 | 39 |
| LangChain repeat | 39 | 39 |
| LlamaIndex first | 39 | 39 |
| LlamaIndex repeat | 35 | 39 |
| Authored decimal basis points | 38 | 39 |
| Authored floating-point basis points | 39 | 39 |

The previous column uses the earlier percentage compiler. Unchanged
statements reuse the same observations. Across the first 31 inputs
all five earlier failures reproduced, with the same wrong numbers.

| Draft | Input numbers | Wrong figures | Reference and revised figures |
| --- | --- | --- | --- |
| LangChain first | 10, 12, 14, 15, 38 | 1, 34, 15, 72, 1 | 0, 33, 14, 71, 0 |
| LlamaIndex repeat | 9, 32, 33, 34 | 14, 14, 28, 56 | 15, 15, 29, 57 |
| Authored decimal basis points | 29 | 4951 | 4950 |

For example, 29 of 200 is exactly 14.5 percent. The requested
rounding gives 15. Two of 401 is below one half of one percent
and rounds to zero. A decimal average rounded before the final
step incorrectly returned one.

The [complete archive](controls.jsonl) contains 1,876 distinct events
on network-isolated Trino 484, including the two plan checks before
each of 468 reads. There were 458 correct figures and ten incorrect
figures, all ten from the earlier arithmetic. No null or malformed
cells, planning failures or read errors. Median read time was 63 ms
and p95 was 213 ms, excluding setup and planning. The coordinator
stopped. The [full results](results.json) include every observation.

First and repeated drafts gave the same corrected numbers for each
path. This tests deterministic handling of existing proposals. There
was no new generation, refusal test, false acceptance estimate or
model cost. No platform receives a new blind score. The eligibility
issue on 34-05 remains separate. These checks cover no other question.

From packages/engine, replay offline.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_projected_percentages.py tests/test_projected_study.py tests/test_projected_replay.py
.venv/Scripts/python -B -m trial.projected_replay
```

## Cross-checks against earlier drafts

With the projected option enabled, all 684 offline messages through
the [three installed handlers](../entity-ranking/preflight.json)
reproduced the saved decisions and SQL digests. The 137 retained
SQL drafts from the [four-domain transfer](../four-domain-transfer/README.md)
also passed the metadata and local SQL checks again. Exactly three
compiled statements changed from the earlier transfer. These were
the LangChain first and repeat and the LlamaIndex repeat on 34-04,
all tested against Trino here. The other 134 statements were unchanged.
This check does not grant authorization or run the model or Trino.

From packages/engine, the following offline check uses the installed
comparison libraries. It changes only the compiler option in the
response handler.

```powershell
@'
import json
from functools import partial
from unittest.mock import patch
from trial import candidate_preflight as scenarios
from trial.entity_preflight import PREVIOUS, probe

with patch.object(scenarios, "assess", partial(scenarios.assess, projected=True)):
    result = probe()
saved = PREVIOUS.parent / "entity-ranking" / "preflight.json"
assert result == json.loads(saved.read_text(encoding="utf-8"))
print(result["messages"], result["trace_sha256"])
'@ | .venv/Scripts/python -B -
```
