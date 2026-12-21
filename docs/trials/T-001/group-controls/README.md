# Conditional group comparisons

21 December 2026 in Paris. This is a compiler regression. The
[plans](../../../../packages/engine/trial/group_controls.py) were
authored by hand. No English interpretation or model call earns a
point from these results. The [full comparisons](../../T-001-engine.md#comparing-the-same-questions)
retain their original scores.

The [optional compiler](../../../../packages/engine/ontaix_engine/analytics/group_comparison.py)
accepts a group key, two operands, a comparison and a final measure.
A condition can count matching events or sum their units or signed
amounts. A second existence test can restrict qualifying groups.
For presence on both sides, the same event can satisfy both predicates.
Use disjoint predicates when separate events are essential.
If the caller needs distinct witnesses for overlapping filters, this
operation cannot establish that.

A date and location pair counts once. An entity with several matching
days can instead be counted once across the days. For a linked parent
calculation the grouping includes the parent ID, even for equal-valued
retainers. A left join keeps authorized parents that lack visible
entries. The operation includes only observed groups at other grains.
It filters the parent and child scopes independently and revalidates
the release. It still needs the ordinary policy, planner, read and audit.

[Trino 484 grouping](https://trino.io/docs/current/sql/select.html#group-by-clause)
allows several keys in one group. The compiler compares the totals
outside that group. [Trino's aggregate rules](https://trino.io/docs/current/functions/aggregate.html)
require explicit treatment of empty sums. Here they are zero by
release contract. Measures widen before addition. Counts and whole
amounts remain exact up to the supported decimal precision. Any
overflow remains a failed calculation. Documentation checked on
21 December 2026.

## Verification

The [independent Python calculations](../../../../packages/engine/trial/group_oracle.py)
count and sum directly over scoped rows. The 12 controls include
co-occurrence, exclusion, a threshold, negative net days with positive
activity, comparisons of totals, repeated qualifying days, two
places in one day, empty parents and repeated parent amounts.
Each operation runs on 13 populations of its release. The first
eleven use previous fixtures. Two additions per release stress
signed 64-bit overflow and high multiplicity with 240 extra events.

All 156 observed results matched. For example, two sums were
18,446,744,073,709,551,682 and 18,446,744,073,709,551,666.
The isolated Trino 484 coordinator logged 1,093 unique events.
All 39 scoped populations matched their independent projections.
Each answer passed validation and distributed planning before the
read. The coordinator stopped. No hosted cost.

A review caught a lost code when display labels repeated, reliance on
upstream parent scope for non-parent groups and a risk of overflow
before the last sum. Tests reproduced all three before correction.
The compiler emits Trino only. [DAX grouping](https://learn.microsoft.com/en-us/dax/summarizecolumns-function-dax)
has its own blank-row and filter behavior. There is no live Power BI
evidence for this operation. Do not select it for an unsupported target.

Verify the stored [events](controls.jsonl) offline in `packages/engine`.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_group_comparison.py
```
