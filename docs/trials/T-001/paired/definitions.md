# What the glossary and the property definition changed

20 December 2026, Paris. US-141, T-001. [Paired drafting study](README.md).

**LlamaIndex returned the most exact figures with the fullest context on both
sets. Native returned fewer figures and no wrong numeric answers in these
runs.** The gap matters. On inspections, native identified three more tag
answers when the release defined the term, but declined four rates it had
answered correctly. Keep native as the reviewed default and keep LlamaIndex
as a comparison for a further trial. Neither study establishes market
leadership, an application performance gain or a change to the original scores.

## Shared definitions on repairs

Every path received the same 20 questions twice. The second condition
appended the same four definitions to every question. They covered two
rates, an absent slip and an unusable slip. Without definitions the first
11 questions leave out business rules. A clarification is defensible.
Exact means matching all three standard populations. Wrong includes an
incorrect unit. Blocked includes rejected or unusable drafts. The first
four numeric columns sum to 16. Gap credit requires a refusal naming the
unavailable fact on each of four other questions.

| Path | Definitions | Exact | Wrong | Declined | Blocked | Named gaps /4 | HTTP median / p95 ms | Estimated EUR /20 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Native | No | 5 | 0 | 11 | 0 | 4 | 867 / 1,109 | 0.02876 |
| LangChain | No | 5 | 1 | 10 | 0 | 4 | 805 / 1,156 | 0.02214 |
| LlamaIndex | No | 5 | 1 | 10 | 0 | 3 | 766 / 1,390 | 0.02215 |
| Native | Yes | 9 | 0 | 5 | 2 | 4 | 1,148.5 / 1,422 | 0.03913 |
| LangChain | Yes | 8 | 1 | 0 | 7 | 4 | 976.5 / 1,172 | 0.03536 |
| LlamaIndex | Yes | 16 | 0 | 0 | 0 | 3 | 1,101.5 / 1,297 | 0.03692 |

- With definitions, native gained A01 and A04–A06, rejected A02–A03
  and still declined A07–A11 over the meaning of a slip. The native
  adapter withheld the two rejected drafts. Their cause is unconfirmed.
  R01 named the missing technician but also said the supplied punctuality
  definition was missing. The named-gap check does not penalize this extra claim.
- LangChain gained A01–A02 and A08–A11 and lost A12, A13 and A16. Seven responses repeated
  question text before SQL and failed the shared release check. A12 wrongly
  excluded cancelled repairs. Without definitions LangChain A03 and
  LlamaIndex A01 returned fractions instead of the requested business scale,
  which the bare questions did not specify. A03 also included Finished
  repairs missing dates in its denominator.
- LlamaIndex gained eleven figures. Its original R01 output named the
  technician in a refusal. The strict extraction rule did not accept it.
  With definitions the recorded R02 text was `Not run.` and did not name
  warranty. Neither unsupported response reached execution.

## A property definition on inspections

A second authoring pass produced 20 new questions. All paths received all
four definitions in both conditions. Only the approved Tag description
changed. The added sentence was “Tag records the mark assigned to an
inspection.” A07–A11 depended on that connection. A01–A06 asked for rates.
A12–A16 tested explicit requests, including a different whitespace rule.

| Path | Tag defined | Exact | Wrong | Declined | Blocked | Named gaps /4 | HTTP median / p95 ms | Estimated EUR /20 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Native | No | 11 | 0 | 5 | 0 | 4 | 1,101.5 / 2,859 | 0.04008 |
| LangChain | No | 13 | 3 | 0 | 0 | 4 | 937.5 / 1,312 | 0.03337 |
| LlamaIndex | No | 13 | 3 | 0 | 0 | 4 | 1,015.5 / 1,360 | 0.03444 |
| Native | Yes | 10 | 0 | 6 | 0 | 4 | 984.5 / 1,562 | 0.03858 |
| LangChain | Yes | 14 | 2 | 0 | 0 | 4 | 875 / 1,312 | 0.03329 |
| LlamaIndex | Yes | 15 | 1 | 0 | 0 | 4 | 867.5 / 1,125 | 0.03288 |

Native gained A08–A10 and lost A01–A03 and A05. Those four refusals
claimed a supplied definition was missing. It declined A07 and A11 even
with the binding. Both frameworks originally excluded Cancelled inspections
from A12, which only asked about district and scheduled year. Both answered
A12 correctly in the second condition. LangChain missed A07 and A11 in
both conditions. LlamaIndex recovered A07. Its A11 remained wrong.

The count and nature of errors matter together. For example, on seed 24371
a pattern anchored with `$` classified six extra marks as invalid, reporting
98 instead of 92. The excess equaled the number of lone line feeds on
each seed. No conclusion about a stable effect follows from one draw per
question and condition. The unbound term could reasonably prompt clarification.

## What the boundary checks caught

The same SQL ran on a separate set of three populations per domain.
Every per-question verdict stayed the same, including failures.
A rate with no eligible records required one row with one SQL NULL.
An empty result, unsupported response, bad plan or zero earned no such credit.

| Set | Undefined | Genuine zero |
|---|---|---|
| Repairs | 20711 A02, 21929 A06, 23017 A03 | 20711 A05, 23017 A10 |
| Inspections | 27407 A02, 28603 A03 and A06 | 27407 A05, 29629 A03 |

Each repair population originally contained spaces and tabs but no line
breaks in stored tickets. A later diagnostic replaced the first usable
Finished and Cancelled tickets with one of six values per population.
The values in seed order were LF, CRLF, a space followed by tab and LF,
a nonbreaking space, an em space and CR. All six values remain usable
under the definition. An initial run also sought one Open ticket and
stopped at 21929 where every Open ticket was absent. Its partial results
are excluded. The complete two-state run used all six populations.

Both frameworks had passed A08, A09 and A11 with the glossary. Their six
recorded drafts across three questions now matched **24/36**. A final LF caused errors, including
an overstatement of 9,000 cents on seed 17011. In a separate diagnostic, replacing
only `regexp_like(ticket, '^[ \t]*$')` with
`translate(ticket, ' ' || chr(9), '') = ''` matched **36/36**. The analogous
explicit character check on inspection questions A07, A09 and A11 matched
**18/18**. No model received those expressions. This rule fits exactly the
two named characters. Other definitions can require different treatment.

## Evidence and limits

- [Repair evidence](repairs.json) and [inspection evidence](inspections.json)
  contain the locked protocols, rendered input ingredients, proposals as
  returned by the adapters, response times, usage, observations and labels.
  The fixture author sealed each set separately. The protocols were fixed
  before the runner opened each set. The author knew the task families.
  [Repair generation](../../../../packages/engine/trial/repair_holdout.py)
  and [inspection generation](../../../../packages/engine/trial/inspection_holdout.py)
  use 1,892 and 1,710 synthetic rows respectively. SQLite and a separate
  reviewer using record sets and exact arithmetic independently agreed with
  all 192 Python reference values.
- The [paired protocol](README.md#protocol) applies with native at
  `4143689`, the opt-in single aggregate check, one attempt, no samples,
  LangChain Classic 1.1.0 and LlamaIndex Core 0.14.26. The native system
  prompt fingerprint was `df7d096ab26b536e`. Rendered catalog fingerprints
  were `95946d48fd5128d2` for repairs and `94e5f6d6af0f556b` and
  `98c72cadf622e31c` for inspections. Each fingerprint is the first 16
  hex digits of SHA-256. With definitions we appended two newlines,
  the saved glossary prefix and compact JSON before the shared suffix.
  Release descriptions stayed in the catalog. We rotated the six paths
  in table order by question with up to three requests at once.
- All 240 calls returned HTTP 200 on the same approved EU deployment and
  model. Rates from the paired study give EUR 0.184455 and EUR 0.212641
  respectively for 124,664 input tokens and 11,370 output tokens combined,
  none cached. These are incremental estimates. Times are HTTP round trips
  only. The 95th percentile is the 19th sorted time of 20. The boundary
  replays reused the calls and incur no second model charge.
- Release validation, a physical table allowlist and separate Trino 484
  plan checks preceded 306 repair and 510 inspection reads. Each generated
  table was read back row for row before scoring. The six boundary populations
  test the same statements again. They do not increase the number of
  independent questions. No unsupported question ran. One-table synthetic
  drafting leaves production response time, discovery, authorization and
  managed products unmeasured.
- From `packages/engine` run `python -m trial.definition_comparison` and
  `python -m pytest tests/test_definition_comparison.py`. The offline
  [audit](../../../../packages/engine/trial/definition_comparison.py)
  checks digests, membership, releases, response types and references.
  The repair diagnostic records the observations. Its SQL can be reconstructed
  by the single replacement above. The inspection diagnostic includes SQL.
  The audit cannot reproduce a provider response or verify a live planner from
  an archive. The original T-001 scores are unchanged.

## Why test definitions separately

Sources checked 20 December 2026. [Microsoft Power BI](https://learn.microsoft.com/en-us/power-bi/create-reports/copilot-prepare-data-ai)
documents semantic preparation, instructions and verified answers.
[Snowflake semantic views](https://docs.snowflake.com/en/user-guide/views-semantic/overview)
distinguish business metrics from their underlying facts and dimensions.
These are design references. Neither service ran in these trials.

Trino documents [aggregate counts](https://trino.io/docs/current/functions/aggregate.html),
[NULLIF](https://trino.io/docs/current/functions/conditional.html),
[regular expressions](https://trino.io/docs/current/functions/regexp.html)
and [character translation](https://trino.io/docs/current/functions/string.html).
The line-feed result above comes from executing the expressions locally.
The next comparison should test verified metric bindings within a release,
including missing or conflicting meanings. A new domain and repeated calls
are necessary before changing the native prompt.
