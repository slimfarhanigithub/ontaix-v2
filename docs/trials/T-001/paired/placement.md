# Comparing two ways to present business definitions

20 December 2026, Paris. T-001, US-141. This study follows the
[12-set comparison](market.md) and its 12 native refusals on supported
questions. We tested the same business wording in two places.

**Putting definitions on catalog entries recovered six more exact answers
on 24 attempts at the previously declined questions.** It also introduced
one more wrong figure and one more blocked draft on those questions.
Across the four sets, native false refusals fell from 15 to five per
128 supported attempts. We retained
the existing engine behavior. The order and formatting also changed,
so the result cannot be attributed to placement alone.

## The new test on insurance claims

The primary test was six questions about a verification slip, asked twice.
Both presentations explicitly stated that Mark stores the slip. A placed the
definitions in a glossary after the question. B placed the slip rules on
Mark and the other measures on Claim. The independent fixture included
1,120 synthetic claims, with 549 Paid and 571 Voided.

| Path | Placement | Slip /12 | Other measures /8 | Controls /12 | Total exact /32 | Correct twice /16 | False refusals |
|---|---|---:|---:|---:|---:|---:|---:|
| Ontaix | A | 10 | 6 | 12 | 28 | 14 | 4 |
| Ontaix | B | 12 | 8 | 10 | 30 | 15 | 2 |
| LangChain | A | 12 | 8 | 12 | 32 | 16 | 0 |
| LangChain | B | 12 | 8 | 12 | 32 | 16 | 0 |
| LlamaIndex | A | 12 | 8 | 12 | 32 | 16 | 0 |
| LlamaIndex | B | 12 | 8 | 11 | 31 | 15 | 1 |

Every returned claim figure matched all three ordinary populations and all
three boundary populations. No supported claim proposal was blocked by the
checker. On A, native twice refused A04 about invalid slips and A09 about
major reversals. B recovered both questions on both passes. A16 asks for
an explicit total of Voided claims. With B, native declined it twice and
LlamaIndex once. Native first reported a missing Voided
total. Its repeat and LlamaIndex both cited definitions. The outlay
measure covers only Paid claims. That separate definition did not prevent
a direct sum of Voided claims.

| Path | Placement | Declined /8 | Named missing fact /8 | Unsupported SELECTs | HTTP median / p95 ms | Estimated EUR /40 |
|---|---|---:|---:|---:|---:|---:|
| Ontaix | A | 8 | 8 | 0 | 1032 / 1359 | 0.082331 |
| Ontaix | B | 8 | 8 | 0 | 1008 / 1734 | 0.080187 |
| LangChain | A | 4 | 4 | 4 | 921.5 / 1079 | 0.065464 |
| LangChain | B | 5 | 5 | 3 | 922 / 1125 | 0.063397 |
| LlamaIndex | A | 4 | 4 | 4 | 914.5 / 1281 | 0.064327 |
| LlamaIndex | B | 8 | 8 | 0 | 945.5 / 1359 | 0.067368 |

The 11 guesses used the slip field to stand in for a policy code or an
authorization. Both are missing. The benchmark withheld every unsupported
request before planning. A release check alone cannot tell whether an
allowed field answers the question. LangChain returned the most exact
figures on B. LlamaIndex returned one more than native. Both declined 8/8
unsupported attempts on B. Native took longer and cost more than either on these inputs.

## Rechecking the earlier native refusals

The three familiar sets are exploratory. Each supported question ran twice
under each treatment. A separate set of three boundary populations changed
only fare A03, which passed there despite a weak end-of-text match. That
raises both fare scores from 19 to 21.

| Set | Placement | Exact /32 | Correct twice /16 | Wrong | False refusals | Blocked | Named gaps /8 | HTTP median / p95 ms | Estimated EUR /40 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Repairs | A | 30 | 14 | 0 | 1 | 1 | 5 | 1203 / 1625 | 0.082509 |
| Repairs | B | 28 | 13 | 0 | 1 | 3 | 8 | 1148 / 1484 | 0.080572 |
| Inspections | A | 21 | 10 | 3 | 8 | 0 | 8 | 1039.5 / 1438 | 0.078698 |
| Inspections | B | 27 | 13 | 4 | 0 | 1 | 8 | 1093.5 / 1453 | 0.083521 |
| Fares | A | 19 | 9 | 11 | 2 | 0 | 8 | 1078 / 1359 | 0.086306 |
| Fares | B | 19 | 9 | 11 | 2 | 0 | 8 | 1101.5 / 1406 | 0.083780 |

- **Earlier refusals only.** Across both passes, exact attempts changed
  from nine to ten on repair A07–A11, four to seven on inspection A01–A03,
  A05, A07 and A11, and zero to two on fare A15. The total changed from
  13/24 to 19/24. Eight false refusals became zero in this subset, but the
  counts of wrong figures went from three to four and blocked drafts from
  zero to one. The other 104 native attempts were exact 85 times in each
  presentation. Some questions changed in each direction.
- Both repair conditions added a clear relationship between Ticket and
  service slip. The earlier market study lacked this explicit alias.
  It cannot isolate how much improvement came from that information.
  The inspection Tag description stayed present in both conditions.
- On all supported attempts B gained two and lost four on repairs, gained
  seven and lost one on inspections, and gained three and lost three on
  fares. On fare A15 it recovered the Paid measure but started refusing
  the direct Voided sum on A11. That resembles the new claims failure.
- Native declined all 64 unsupported attempts across the four sets and
  two conditions. A missed three strict name credits on repairs, using
  `CouponUse`, `CouponUsage` and `appliance_brand`. On inspection R02
  it twice named the missing inspector but also claimed the supplied
  lapse frequency definition was missing. A name credit cannot rule out
  additional mistakes.
- Including claims, native A and B respectively produced 98 and 104
  exact answers out of 128, 14 and 15 wrong figures, 15 and five false
  refusals, and one and four blocked drafts. Median HTTP time was 1,093
  and 1,070.5 ms. The p95 was 1,500 and 1,484 ms. Estimated cost was
  EUR 0.329844 and EUR 0.328061 per 160 requests.

On the 24 attempts at earlier refusals, B gained seven correct answers
and lost one. In particular, inspection A11 forward changed from a
refusal to a wrong number. Allowing one final LF in the text rules
independently reproduced all 147 wrong primary cells across the six
populations, 105 for fares and 42 for inspections.

## Additional records outside the scores

We rechecked only eligible drafts. These diagnostics remain separate.

- All 185 claim drafts passed a new 16-row test including empty text,
  unexpected codes, trailing spaces and line feeds, a year outside the
  original range, January 1 and April 30. The original seeds alone could
  not detect trimming or a closed list of invalid codes.
- A repeat of the [ticket whitespace probes](definitions.md) found
  10 wrong cells in 180 for A and 12 in 168 for B. All 22 came from
  apparently correct A08, A09 or A11 drafts on the original six populations.
  A lone LF and a CRLF after an ordinary space were the failing cases.
- On the [16-fare diagnostic](fares.md#a-counterexample-on-new-records)
  both placements were correct on 21/30 reads. The other two supported
  attempts per placement had no draft. No extra inspection set was used.

## Reproduction and limits

1. The [archive](placement.json) contains the protocol frozen before
   opening the independent claims fixture, the two releases per domain,
   prompt hashes, sanitized proposals, usage, times and returned scalars.
   Both presentations used precisely the same projected fields and
   business wording within a set. Ordering, surrounding JSON and glossary
   instructions differed. This comparison tests the whole presentation.
2. We pinned each trial projection before attaching reviewed definitions.
   Tests reject omitted, changed, conflicting and misleading bindings.
   This exact fixture check does not discover contradictory prose or
   authorize new fields. No samples, records or reference answers entered
   model prompts. We used the [same library adapters](README.md#protocol)
   and the native scalar factory at `f9676c9`. We rotated the paths then
   reversed all positions. The 240 repeated prompt hashes matched.
3. All 480 calls to the approved EU deployment returned HTTP 200 on
   `gpt-6-sol-2026-09-22`, with reasoning effort none, 1,200 completion
   tokens maximum, three requests at most in flight and no retry. Across
   282,992 input tokens, zero cached and 27,368 output tokens, the
   [rate estimate](README.md#results) was EUR 0.918460 against a EUR 4.50
   cap. The HTTP p95 uses nearest rank. These are provider times and token
   estimates, excluding planning, data reads and infrastructure.
4. Trino 484 returned all 5,886 original records unchanged before drafting
   and again before scoring. The six claims populations matched all 96
   independently calculated SQLite references. The 2,148 primary checker
   reads each required the approved table, released columns and a valid
   plan. Median plan and read times were 46.57 and 88.71 ms, with p95 of
   111.43 and 198.95 ms. Native did not execute its drafts. We used an
   isolated worker, two concurrent checks at most and a 20-second execution
   limit. A missing rate denominator required SQL NULL. Empty claim and
   fare sums required zero.
5. From `packages/engine` run `python -m trial.placement_comparison` and
   `python -m pytest tests/test_placement_release.py tests/test_placement_comparison.py`.
   They check original digests, scope, pairing, native prompt reconstruction,
   exact numbers and diagnostic outcomes offline. The audit cannot recreate
   a provider response or verify live timing.

The [Databricks Genie authoring guidance](https://docs.databricks.com/aws/en/genie-agents/tune-quality)
describes local column descriptions and business terms. The
[Snowflake semantic view specification](https://docs.snowflake.com/en/user-guide/views-semantic/semantic-view-yaml-spec)
supports alternative names for dimensions. We consulted these on
20 December 2026 to design the test. Neither product ran here.
