# When a measure changes the answer to a different question

20 December 2026, Paris. T-001, US-141. This experiment extends the
[definition placement comparison](placement.md). We kept approved
definitions on their catalog entries and changed two lines of the
native system prompt for single aggregates.

**Keep the current native path.** On a new parcel test the candidate
answered 31 of 32 supported attempts exactly. The baseline answered 22,
LangChain 23 and LlamaIndex 22. Both libraries were faster and cheaper.
Across the five sets, six previously correct attempts regressed. Five
were blocked, including two repairs, two fares and one depot count. The
sixth gave a wrong inspection count. The candidate failed five predeclared
checks. Ordinary Ask, eligibility checks and the opt-in aggregate path
remain unchanged.

## What went wrong at the depot

The independent test has 1,164 synthetic parcels, 779 Stored and 385
Returned. Floor load counts the weight of Stored parcels only. A request
for the weight of all parcels with a particular note includes Returned
parcels too. On the first population, a request for all qualifying
parcels at Stone Yard should yield **27,800 grams**. Each baseline
returned **13,228 grams** by dropping Returned parcels. The candidate
gave the correct total.

| Path | Entire note /12 | Complete line /6 | Other controls /14 | Exact /32 | Correct twice /16 | Wrong /32 | Blocked /32 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ontaix current | 4 | 4 | 14 | 22 | 11 | 10 | 0 |
| Ontaix candidate | 12 | 5 | 14 | 31 | 15 | 0 | 1 |
| LangChain | 5 | 4 | 14 | 23 | 11 | 9 | 0 |
| LlamaIndex | 4 | 4 | 14 | 22 | 11 | 10 | 0 |

We asked 16 supported and four unsupported questions twice. Each exact
answer must match all three ordinary populations. We scored the same
drafts on three boundary populations separately. The table is identical
on both splits. On the first pass the four paths in table order answered
11, 16, 12 and 11 correctly. On the second they answered 11, 15, 11
and 11. All four correctly named all eight missing facts across the two
passes, without proposing SQL. No path falsely refused a supported depot
question. A technical rejection counts as blocked.

The candidate got all six whole-note questions right twice. The other
three paths each got two right twice. For complete lines, East Basin
question A08 passed once and was blocked on the candidate's return pass.
The current path got that question right both times.

### Check the figures independently

An [independent SQLite calculation](../../../../packages/engine/tests/test_scope_references.py)
matches all 96 depot reference values using character classes, exact
string comparison and line-feed delimiters. All paths had the same
instruction to return zero for an empty sum. Each of seven weight
questions has one zero per split. Undefined rates on the earlier sets
still require SQL NULL.

We could reproduce all 150 incorrect depot values across the six
populations by allowing one final line feed on a cage tag and applying
the Stored filter to three raw weight totals. A01 and A02 counted
extra tags. A03 combined both mistakes. A06 and A09 dropped Returned
parcels. These are counts of erroneous values within the 29 incorrect
drafts across the three baselines. They are correlated observations.

Other checks show where this fixture helps and where it is weak.

- Looking at only the first two lines misses 62 parcels with a ramp scan.
  Counting each matching line adds 16. Treating every line separator
  recognized by Python's `splitlines` as a line feed adds 38.
- A06 needs the depot filter. Omitting it happens to pass all ordinary
  populations but fails on seeds 83431 and 84107.
- Every date is in 2026. A15 lacks an exact `Ramp checked` followed
  only by a final line feed. Neither a year omission nor that particular
  weak end condition is reliably exposed here.

## Did the gains hold on familiar questions?

For each cell the current path appears first. Each set has 16 supported
questions asked twice. Wrong figures, false refusals and technical
blocks are separate outcomes on the ordinary split.

| Set | Ordinary exact /32 | Boundary exact /32 | Correct twice, ordinary /16 | Wrong | False refusals | Blocked |
|---|---:|---:|---:|---:|---:|---:|
| Repairs | 28 → 29 | 28 → 29 | 13 → 13 | 0 → 0 | 0 → 0 | 4 → 3 |
| Inspections | 28 → 31 | 28 → 31 | 14 → 15 | 4 → 1 | 0 → 0 | 0 → 0 |
| Fares | 19 → 30 | 21 → 30 | 9 → 14 | 11 → 0 | 2 → 0 | 0 → 2 |
| Claims | 30 → 32 | 30 → 32 | 15 → 16 | 0 → 0 | 2 → 0 | 0 → 0 |
| All four | 105 → 122 | 107 → 122 | 51 → 58 | 15 → 1 | 4 → 0 | 4 → 5 |

On the boundary split, questions right twice rose from 52 to 58.
All 32 unsupported attempts on each native path were declined with the
required terms and no SQL. Across the four sets plus the depot, ordinary
exact answers rose from 127 to 153 of 160. Wrong answers fell from 25
to one and false refusals from four to zero. Blocks rose from four to six.
Both prompts blocked repair A01 on the first pass. The five other
candidate blocks were new.
The control repeated all 160 prompts from placement B on the four earlier
sets. Seven verdicts changed despite identical prompt hashes. This
comparison uses the concurrent control and keeps the earlier scores.

### Why the candidate stays out

The [frozen protocol](scalar-scope.json) required every condition to
pass. It required gains in attempts and in questions correct twice,
preservation of correct depot answers and supplementary results, complete
line matches, protections against new wrong values and refusals, and
a combined median under 125% of the current path.

1. Complete lines failed on both splits. Fare A07 and A09 were blocked
   on the first pass and depot A08 on the return pass.
2. Depot A08 also failed preservation of a previously correct answer
   in each split. The same failure triggers two distinct requirements.
3. On the extra records, 14 previously correct values were lost. The
   first-pass blocks on repair A02 and A03 cost six values each, and
   the two blocked fare attempts cost one each. Of 256 possible checks
   per path, the current path returned 228 values with 207 correct.
   The candidate returned 236 with 236 correct. A higher total cannot
   replace the missing answers.

The candidate also newly missed inspection A09 on its first pass.
It looked for a character other than a space or tab at either end of
the mark. A letter surrounded by spaces is still valid. That mistake
omitted 35, 50, 42, 38, 68 and 39 valid marks across six populations.
The per-domain wrong-answer count improved, so this individual
regression does not independently fail the frozen rule. Preserve it in
future tests.

## Cost and elapsed time

Each row covers all 40 requests, including missing facts. Time is the
HTTP round trip in milliseconds. The 95th percentile is the 38th
ordered result. Cost uses the trial's EUR rate estimates, not an invoice.

| Set | Path | Median ms | p95 ms | Max ms | EUR |
|---|---|---:|---:|---:|---:|
| Depot | Ontaix current | 1,039 | 1,641 | 1,812 | 0.086595 |
| Depot | Ontaix candidate | 1,031 | 1,500 | 1,531 | 0.092983 |
| Depot | LangChain | 851.5 | 1,109 | 1,281 | 0.067540 |
| Depot | LlamaIndex | 859.5 | 1,265 | 1,329 | 0.066851 |
| Repairs | Ontaix current | 1,046.5 | 1,406 | 1,547 | 0.081316 |
| Repairs | Ontaix candidate | 969 | 1,343 | 2,015 | 0.088350 |
| Inspections | Ontaix current | 1,047 | 1,328 | 1,360 | 0.083631 |
| Inspections | Ontaix candidate | 976.5 | 1,312 | 1,469 | 0.091233 |
| Fares | Ontaix current | 1,016 | 1,297 | 2,656 | 0.083758 |
| Fares | Ontaix candidate | 1,054.5 | 1,312 | 1,656 | 0.092290 |
| Claims | Ontaix current | 1,039 | 1,391 | 1,937 | 0.080483 |
| Claims | Ontaix candidate | 1,054.5 | 1,328 | 1,422 | 0.090185 |

Over 200 calls each, current and candidate median times were 1,038.5
and 1,031 ms. Their p95 times were 1,406 and 1,375 ms. Estimated cost
rose from EUR 0.415783 to 0.455041. These timings exclude the planner,
data setup, checking and application overhead.

## Separate failure diagnosis

Ten supported calls were technically rejected across six question IDs.
The [diagnostic archive](scalar-diagnosis.json) covers a separate,
predeclared 36 calls on those six IDs. We reused the same 12 prompt
hashes, repeated each three times, reversed the middle order and
allowed two simultaneous requests. Each call had one attempt.

| Path | Exact /18 | Shape rejection | Plan rejection | Median ms | p95 and max ms | EUR |
|---|---:|---:|---:|---:|---:|---:|
| Ontaix current | 17 | 1 | 0 | 1,211 | 1,469 | 0.042905 |
| Ontaix candidate | 15 | 0 | 3 | 1,265.5 | 1,594 | 0.046569 |

Current repair A01 failed the single-aggregate check on pass one.
Candidate fare A09 failed planning on pass three and depot A08 on
passes one and two. No rejected SQL was retained or executed. All 32
accepted drafts matched 192 primary and 113 supplementary values,
including 24 NULLs. The separate estimate for 24,234 input and 3,333
output tokens was EUR 0.089474 against a EUR 1 cap. These repeats
identify stages worth testing. They cannot establish why any earlier
draft failed and do not replace earlier failures.

## Reproduction and limits

- The protocol and two candidate lines were sealed before the independent
  depot questions were opened. The candidate separated named measures
  from raw requests, specified how to name missing facts and gave text
  matching guidance. We changed these together. Their individual effects
  remain unknown.
- The [Trino regex guide](https://trino.io/docs/current/functions/regexp.html)
  and [Java Pattern documentation](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/regex/Pattern.html)
  distinguish a whole input from a line. A final separator can be accepted
  by `$`. For whole text we tested `\A` and `\z`. For complete lines we
  asked for a split on the specified separator and a check of every element.
  Trino documents [split](https://trino.io/docs/current/functions/string.html)
  and [any_match](https://trino.io/docs/current/functions/array.html).
- We used the native factory at `54a0ba0` with one attempt and
  `single_aggregate=True`. The [same SQL-only adapters](README.md#protocol)
  used LangChain Classic 1.1.0, Core 1.9.5 and LlamaIndex Core 0.14.26.
  All received the same question, synthetic release context and common
  requirements per case. Library templates, output format instructions
  and validation differ. The new release exposes a single table with six
  fields and maps Note to the intake message. No rows, profiles or
  reference answers entered the prompts.
- We rotated paths and reversed the full order per set. All 240 prompt
  hashes matched on repeat. All 480 responses on the approved EU
  deployment returned HTTP 200 on `gpt-6-sol-2026-09-22`. Reasoning
  effort was none, with a 1,200-token completion limit, no retries and
  at most three concurrent calls. The estimate for 315,408 input tokens,
  zero cached and 28,816 output tokens was EUR 1.005215 against the
  EUR 4.50 cap. The EUR rates per million were 2.187685 input,
  0.218769 cached and 10.938426 output.
- We verified all 7,050 rows across 30 populations before drafting and
  again before scoring. The isolated Trino 484 checker required a scoped
  physical table and valid plan before each read. Native also planned
  accepted drafts without executing them. The trial intercepted unsupported
  requests before planning. All 96 named refusals had no SQL. This
  benchmark control gives no production guarantee.
- With two simultaneous checks at most and a 20-second execution limit,
  the 2,220 primary plans and reads took medians of 43.45 and 80.98 ms
  and p95 of 84.94 and 154.04 ms. On 464 supplementary checks the
  medians were 44.02 and 82.73 ms and p95 was 84.73 and 159.43 ms.
  The first scoring run stopped after the six repair populations when
  the diagnostic renderer used the wrong helper. We fixed the helper,
  checked the cached results and resumed without another provider call.
- From `packages/engine` run `python -m trial.scope_comparison`,
  `python -m trial.scope_diagnostic` and
  `python -m pytest tests/test_scope_release.py tests/test_scope_comparison.py tests/test_scope_references.py tests/test_scope_diagnostic.py`.
  The replay checks digests, prompt pairing, release scope, coverage,
  values and all promotion conditions. The depot source digest in the
  archive predates formatting of two adjacent string literals in A12 and
  A13. Both versions are pinned and had identical Python syntax trees.
  Offline checks cannot remeasure latency or recreate provider responses.

The depot is a narrow synthetic test. Repeated questions and multiple
populations share the same definitions. Both libraries ran only on the
new set in this experiment. Hosted analytics products, discovery and the
in-app workflow remain outside this comparison. The [12-set results](market.md)
and original T-001 scores are unchanged.
