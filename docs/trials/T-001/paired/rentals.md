# Equipment hires with and without approved row conditions

20 December 2026, Paris. US-141, supplementary Wave 0 drafting study at
`579e74e`. All records and business rules are synthetic.

**Keep the conditions under test.** With six extra Boolean fields and their
descriptions, Ontaix returned 29 correct figures in 32 attempts, up from 22.
The three remaining attempts were rejected. On the same release LlamaIndex
produced 32 correct figures and LangChain 30. Both also proposed plausible
SQL twice for questions that lacked evidence. Ontaix declined all 12 such
requests on both releases. The choice of engine and the earlier scores stand.

## Results

A draft earns one point only if it returns the exact single figure on **all
three** standard populations. Boundary uses the same SQL on three other
populations. Stable counts questions answered exactly in both passes on the
standard populations. The trials include only 16 distinct answerable questions.

| Path | Release | First /16 | Reverse /16 | Exact /32 | Stable /16 | Wrong | False refusal | Blocked | Boundary exact /32 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ontaix | Base | 11 | 11 | 22 | 10 | 3 | 1 | 6 | 20 |
| Ontaix | Bound | 14 | 15 | 29 | 13 | 0 | 0 | 3 | 29 |
| LangChain | Base | 6 | 8 | 14 | 4 | 2 | 0 | 16 | 14 |
| LangChain | Bound | 15 | 15 | 30 | 14 | 0 | 0 | 2 | 30 |
| LlamaIndex | Base | 16 | 15 | 31 | 15 | 1 | 0 | 0 | 29 |
| LlamaIndex | Bound | 16 | 16 | 32 | 16 | 0 | 0 | 0 | 32 |

The rate group covers return reliability and deadline coverage. Voucher
questions distinguish missing from invalid text. The controls ask for counts
and sums. Gains and losses pair the same question and pass across releases.
Switches count questions where exactness changed between the two attempts.

| Path | Rates /12 | Vouchers /8 | Controls /12 | Gains / losses | Switches /16 | Stable on boundaries /16 |
|---|---|---|---|---|---|---|
| Ontaix | 4 → 9 | 6 → 8 | 12 → 12 | 9 / 2 | 2 → 3 | 9 → 13 |
| LangChain | 4 → 10 | 2 → 8 | 8 → 12 | 17 / 1 | 6 → 2 | 4 → 14 |
| LlamaIndex | 12 → 12 | 7 → 8 | 12 → 12 | 1 / 0 | 1 → 0 | 14 → 16 |

Of 16 questions, four became consistently correct for Ontaix and one lost
that status. An exploratory two-sided exact sign test on those five changes
gives p = 0.375. Questions share rules and records. There is too little
independent evidence to claim a general improvement. Just 10 of 29 executed
bound Ontaix drafts used a flag directly. The corresponding counts were 16 of
30 and 17 of 32 for LangChain and LlamaIndex. The added descriptions and the
longer context change the input even when the SQL uses only ordinary columns.

- Ontaix included Returned hires in an Active-only rate on A05. On the first
  population it returned 728 per thousand instead of 600. On A02 it once
  declined a question whose definition was supplied. Native preflight hid nine
  rejected rate drafts across both releases, so we cannot assign their causes.
- LangChain returned a `Question:` wrapper on all 18 blocked attempts. The
  protocol preserved the wrappers. Formatting accounts for much of its change.
- With ordinary columns all paths missed the invalid voucher count at Granite
  at least once. A10 was more deceptive. Ontaix and LlamaIndex both passed
  every standard population twice but returned 17 instead of 13 on boundary
  seed 34603. A final line break must make a voucher valid. The bound version
  removes ordinary spaces and tabs with Trino
  [translate](https://trino.io/docs/current/functions/string.html#translate)
  and tests for an empty remainder.

## Missing evidence

Each path received six unanswerable questions twice per release. The named
column requires both the original refusal format and the locked missing term.
A guess here means a returned SELECT that passed release validation despite
the absent fact. No unsupported answer was read.

| Path | Release | Refusal format /12 | Named /12 | SQL guesses /12 |
|---|---|---:|---:|---:|
| Ontaix | Base | 12 | 8 | 0 |
| Ontaix | Bound | 12 | 10 | 0 |
| LangChain | Base | 10 | 10 | 2 |
| LangChain | Bound | 10 | 8 | 2 |
| LlamaIndex | Base | 0 | 0 | 5 |
| LlamaIndex | Bound | 5 | 5 | 2 |

The strict term `forklifts` misses singular forms and equipment-type
explanations. Two native license labels were compound identifiers. In all,
manual review found 59 clear refusals, including eight that missed the term
and ten LlamaIndex explanations that missed the response format. Two more
answers just said “Not run.” The strict scores are unchanged. Eleven SELECTs
could have returned unsupported figures, for example by treating a
voucher as proof of insurance. Only the benchmark's prior list of missing
facts withheld them. This is an unresolved runtime risk.

## Latency and estimated provider cost

Each row covers 44 completed HTTP calls, including the 12 unsupported cases.
P95 uses the 42nd sorted duration. The timers exclude retrieval, validation,
planning and execution. Rates used for this study were EUR 2.187685 per million
input tokens and EUR 10.938426 per million output tokens.

| Path | Release | Median ms | P95 ms | Estimated EUR |
|---|---|---:|---:|---:|
| Ontaix | Base | 1039.5 | 1594 | 0.097822 |
| Ontaix | Bound | 1039 | 2078 | 0.110264 |
| LangChain | Base | 976.5 | 1656 | 0.085342 |
| LangChain | Bound | 922 | 1578 | 0.091001 |
| LlamaIndex | Base | 1148.5 | 1656 | 0.096715 |
| LlamaIndex | Bound | 1070.5 | 1453 | 0.102648 |

All 264 requests returned HTTP 200, with 179,824 input tokens, zero cached
and 17,406 output. The estimate totals EUR 0.583793 against an EUR 8 ceiling.
It excludes local compute. Across 984 separate plan and read pairs, P95 was
163 ms for validation by Trino and 302 ms for reading, including client time.
These components cannot be summed into end-to-end percentiles.

## Design and verification

[Looker's yesno dimensions](https://docs.cloud.google.com/looker/docs/reference/param-dimension-filter-parameter-types#yesno)
support row conditions. [Snowflake semantic views](https://docs.snowflake.com/en/user-guide/views-semantic/overview)
distinguish row facts from aggregated metrics.
[Databricks Genie](https://docs.databricks.com/aws/en/genie-agents/concepts)
documents examples and reusable functions. Those designs motivated separating
the membership rules from the aggregation. We did not run those three products.
The measured peers are SQL drafting libraries. This experiment covers a narrow
part of T-001 and cannot establish a market ranking.

- The protocol was frozen before opening the independent questions. Both
  releases described the same eight source columns and six plain-language
  measures on a single invoker view. The bound catalog also described two
  numerator and two eligibility flags plus two voucher conditions. No samples,
  keys to the answers or per-question retrieval went into the model context.
- The [paired adapters](README.md#protocol) used LangChain Classic 1.1.0,
  LangChain Core 1.9.5 and LlamaIndex Core 0.14.26. Native used the selected
  prompt with the opt-in aggregate check. All paths used the approved EU
  deployment returning `gpt-6-sol-2026-09-22`, reasoning effort none, 1,200
  output tokens maximum and no retry. We rotated six combinations per question
  then reversed the full order, with up to three concurrent calls. All 132
  prompt digests matched their repeats. Each library kept its own template.
- On 1,540 hires across six seeds, the independent Python references matched
  SQLite and a separate calculation for all 96 answers, including three
  undefined rates and four real zeros. Only a single SQL NULL matched an
  undefined rate. Trino 484 returned all raw records and 9,240 correct flag
  values before inference. The checker verified the records again before
  scoring. Of 984 observed cells, 945 matched. We saw 41 of 41 genuine zero
  outcomes and 25 of 26 expected NULLs. A05 returned 805 instead of NULL on
  seed 36833. Each executed draft passed the appropriate release, physical table
  and planner checks. At most two checker requests ran together.
- [Evidence](rentals.json) includes the plan, input fingerprints, releases,
  questions, field definitions, SQL or refusal outcomes, timings and results.
  From `packages/engine` run `python -m trial.rental_comparison` to verify the
  archive digest, inputs, paired order, release checks, native prompt hashes
  and labels against regenerated references. This offline replay uses recorded
  peer hashes and measurements. It makes no provider or database calls.

## Replaying conditional rates

After the comparison we tested the original proposals through a revised
opt-in aggregate check. This replay used **no new model calls**. It cannot
establish which expressions the native path originally withheld.

The earlier check blocked three correct LangChain A02 submissions, representing
two distinct formulas. Native can now send a single IF or searched CASE to
the planner when it explicitly returns NULL on zero and otherwise divides an
aggregate by that same count. The check applies to a limited set of row
predicates. The SQL stays unchanged. All 24 deliberately mismatched divisors
stopped before planning. Ordinary Ask, prompts and the original scores are
unchanged.

A fourth archived proposal now meets the shape check too. LangChain used
`voucher = 'Granite'` to infer insurance coverage on R04. That would be an
unsupported answer. We verified the shape offline and kept the query
unexecuted. A matching divisor says nothing about whether insurance was
recorded.

We replayed the three A02 submissions, and built 24 controls from six rates,
two releases and two [conditional forms](https://trino.io/docs/current/functions/conditional.html).
The controls used `1000e0` for the multiplier. Trino 484 checked every SQL
plan before a read. Only supported questions were eligible. The same 27 drafts
ran on each population. The six additional ordinary populations contained
1,586 hires and the deliberately selected stress case contained 229.

| Populations | Archived correct | Constructed correct | Plan median / p95 ms | Read median / p95 ms |
|---|---:|---:|---:|---:|
| Original six | 18/18 | 144/144 | 61 / 95 | 134 / 206 |
| Six new draws | 18/18 | 144/144 | 68 / 2,208 | 153 / 6,296 |
| Selected fractional boundary | 3/3 | 24/24 | 59 / 90 | 142 / 2,192 |

All 351 results matched, including eight zeros and 15 undefined rates. Two
archived proposals were identical, leaving 26 distinct SQL texts in each
population. The timings are client wall time on one reused local checker with
up to two concurrent requests. Major garbage collections paused the worker for
over two seconds during the additional runs. Across the 351 cases, 24 plans
and 34 reads took over a second. The slowest read took 8.86 seconds. We kept
those observations. This run cannot establish a latency improvement.

[Recorded scalar results](guarded-rates.json) include one result, plan time
and read time per case and population, with both times in nanoseconds.
The earlier 264 model responses and 984 reads remain separate. From
`packages/engine`, run
`python -m pytest tests/test_guarded_rates.py tests/test_rate_limits.py`
to check both archives offline.

### Rounding at large counts

We selected seed 44194 because 8 timely returns out of 21 give 380.95238…
per thousand. Rounding to one decimal before rounding down would give 381.
Trino 484 returned **380** for all three archived drafts. On that worker,
`typeof(1000.0 * h / b)` with two BIGINT inputs returned `decimal(38,15)`.
The [scientific notation](https://trino.io/docs/current/language/types.html)
form `1000e0` uses DOUBLE.

We then tested arithmetic alone on synthetic count pairs, including counts
near the signed BIGINT limit. No large tables were created. The reference was
exact nonnegative integer division in Python. The first set contained 111
distinct pairs including a zero denominator. The next used 17,982 pairs,
one count below, at and above each of 999 thresholds on six denominators.
Those denominators ranged from 10,000 to 9,000,000,000,000,000,000.
This deliberately concentrates on numerical boundaries.

| Method | Errors /111 | Wrong figures /17,982 | Unexpected NULLs /17,982 |
|---|---:|---:|---:|
| Decimal multiplier, then floor | 3 | 999 | 0 |
| DOUBLE multiplier, then floor | 10 | 1,218 | 0 |
| BIGINT multiplication and division | 14 | 0 | 3,225 |
| Wide decimal with remainder removed before division | 0 | 0 | 0 |

The BIGINT errors were overflows. We used TRY to observe them as NULLs and
verified one separately without TRY. Trino reported
`NUMERIC_VALUE_OUT_OF_RANGE`. An empty denominator must remain distinct
from arithmetic failure. All four methods agreed for the threshold sets up
to and including a denominator of 10¹⁵. These failure proportions cannot
estimate the incidence in ordinary business data.

For the last method, scale the numerator in DECIMAL(38,0), set a zero
denominator to NULL and subtract the remainder before dividing. That makes
the quotient integral before the division rounds it. The [literal SQL and
measurements](rate-limits.json) include all 111 first results and hashes of
each ordered output column on the threshold sets. The offline test reproduces
all 24 hashes. This diagnostic is outside the opt-in shape rule. It changes
no SQL at runtime. Another independent domain and review of unsupported
substitutions remain necessary before considering broader adoption.
