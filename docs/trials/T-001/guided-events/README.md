# Guided planning on two new business domains

20 December 2026 · T-001 · US-141 · Local Wave 0 comparison

**The guided planner got 52 of 60 figures right in the matched replication.**
It led both library paths in this sample but missed the target by three
questions and returned two wrong figures. In the original one-call sample
it finished one behind both libraries. The ranking changed between samples.
These results do not establish a general lead. Native stays selected.
This branch does not enable a new path in the app.

## What was measured

Two separate business writers provided [76 new questions](releases.json).
They had the mill or nursery description, fields, units, definitions and
scope. They did not receive the operation list, earlier trials, model
proposals or populations. Each included 30 answerable questions, six
missing facts and two excluded locations. A numeric answer must match the
reference on **every** one of three populations. Refusals, blocked queries,
unusable replies and planner failures remain in the denominator of 60.
The other 16 requests are scored separately.

| Path | A first /60 | B first /60 | B corrections | B gains | B final /60 | Mill /30 | Nursery /30 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Ontaix guided | 48 | 51 | 3 | 1 | 52 (86.7%) | 28 | 24 |
| Ontaix native direct | 44 | 46 | 5 | 0 | 46 (76.7%) | 24 | 22 |
| LangChain | 49 | 46 | 4 | 1 | 47 (78.3%) | 24 | 23 |
| LlamaIndex | 49 | 49 | 3 | 0 | 49 (81.7%) | 25 | 24 |

In B, guided got seven questions right that LlamaIndex missed and missed
four that LlamaIndex got right. Against LangChain those counts were nine
and four. On the 42 questions every path executed in B, both libraries
were exact on all 42. Each Ontaix path was exact on 41. The difference
in total scores comes from coverage. In A, common coverage was also 42.
Guided got 41 of those right, native 40 and each library 42.

The [preset rule](protocol.md) requires at least 55/60, a strict lead over
both libraries, no wrong figures and no false acceptances. The
[earlier 45/50](../calculation-feedback/README.md) combined responses
from known questions under a different protocol. Its score is unchanged.

## Why there are two samples

A review during the initial run identified a case where a native refusal
with SQL could have received a correction. The four native numeric shape
rejections in A retained only codes. We cannot reconstruct their original
intent. We saw no contradiction in retained proposals and no malformed
native envelope. We stopped A at one call for **all** paths.

Before any answer reads or scoring, we [recorded a separate replication](replication.md).
We fixed contradictory refusal handling, counted malformed native attempts
that contained SQL and suppressed parser warnings with rejected text.
The 304 initial prompts and 608 possible hint variants retained their
original hashes. Every path answered every question again in B. We never
chose between A and B. These are two samples on the same questions.
No additional independent questions are implied.

On the first attempt in **both** A and B, guided got the same 47 questions
right, native 44, LangChain 46 and LlamaIndex 49. Guided gained four and
lost one between first attempts, before any correction. Only one of
guided's three corrections succeeded. After corrections, guided tied
LlamaIndex on the nursery. Its entire three-question lead over that path
came from the mill.

## Errors and refusals

The first six numeric columns cover answerable questions in B after
the eligible corrections. Wrong answers are figures that failed at least
one population. A policy or binding block does not show whether a proposed
query would have returned a correct answer.

| Path | Wrong | Unusable | Unsupported operation | False refusal | Blocked | Plan failed | Correct absent /12 | Correct excluded /4 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Ontaix guided | 2 | 3 | 2 | 1 | 0 | 0 | 12 | 4 |
| Ontaix native direct | 1 | 0 | 0 | 0 | 13 | 0 | 12 | 4 |
| LangChain | 2 | 0 | 0 | 0 | 10 | 1 | 12 | 4 |
| LlamaIndex | 0 | 0 | 0 | 0 | 11 | 0 | 11 | 4 |

In A, guided returned three wrong figures, five unusable drafts, two
unsupported operations and two false refusals. Native direct returned two
wrong figures, one false refusal and 13 blocks. LangChain returned one
wrong figure, nine blocks and one planning failure. LlamaIndex returned
two wrong figures and nine blocks. No provider or SELECT failures occurred.
In B the revisions recovered 29-37 for guided and 28-15 for LangChain.
The [full results](results.json) include individual outcomes for every pass.

- **Guided 29-27** ranked dispatches by date and ID for a question about
  the five largest pot counts. It returned 241, 121 and 42 instead of
  768, 1,070 and 1,368. The available row order is chronological.
- **Guided 29-35** computed a global count and used the earliest day
  for a question about the busiest day. It returned three zeroes instead
  of 79, 24 and 116. Structural validity cannot certify intent.
- Guided declined both longest consecutive-day questions. Its B reply
  for 29-11 missed that the documentation flag and explicit null and
  empty checks can identify notes containing only spaces and tabs.
  Two validation issues remained after correction, 28-34 and 29-19.
  The reply to 29-14 exceeded a structural bound. We retained categories,
  so we cannot diagnose finer details from those rejected drafts.
- Native direct miscounted lots with a documentation gap only on the first
  movement (29-04). LangChain miscounted consecutive days (29-08) and
  qualifying lots (29-26). It counted lot, nursery and date combinations
  where the question asked for distinct lots. The other streak question
  (28-23) failed Trino planning on the LangChain path in both samples.
- LlamaIndex proposed queries about excluded Westport (28-29) and an
  absent cultivar (29-15) in A. In B it again proposed a cultivar query.
  These were three false acceptances across the two samples. All were
  blocked before planning. Every other unavailable request named the
  missing noun in its refusal. Noun matching is a limited reason check.

The runner prevents planning on unavailable requests using known labels.
This is a trial safeguard. It cannot certify production detection. The
calculation language also checks typed place and state constructors.
SQL goes through the released table and binding checks, without equivalent
static checks on each location literal. No missing or excluded case
had a plan or read.

## Equal opportunities and limits

The [guided request](../../../../packages/engine/ontaix_engine/analytics/guided_events.py)
makes role types, literals, predicates and valid output shapes explicit.
The SQL drafters received the same business facts and a numeric outer
aggregate instruction. [PICARD](https://aclanthology.org/2021.emnlp-main.779/)
studies constraints applied during decoding. Here an ordinary model proposes
the entire calculation and a deterministic compiler checks the completed
proposal. [CHESS](https://arxiv.org/abs/2405.16755) describes a broader
multi-stage approach. This test isolates proposal format and one bounded
correction. Neither paper predicts the scores in this report.

The [pinned adapters](../../../../packages/engine/trial/meter_peers.py)
use LangChain Classic 1.1.0 [create_sql_query_chain](https://github.com/langchain-ai/langchain/blob/master/libs/langchain/langchain_classic/chains/sql_database/query.py)
and LlamaIndex Core 0.14.26 [NLSQLRetriever](https://developers.llamaindex.ai/python/framework-api-reference/retrievers/sql/)
in SQL-only mode. The comparison covers these configured integrations.
It does not benchmark every library option or a full [SQL agent](https://docs.langchain.com/oss/python/langchain/sql-agent).
Sources checked 20 December 2026. All paths received the same one-view
catalog, glossary and question with path-specific instructions. No example
drawn from the new bank, reference code or source rows were provided.

We completed the first pass before [selecting revisions](../../../../packages/engine/trial/guided_rounds.py)
from structural checks alone. Typed step or result rejections could receive
one fixed stage hint. SQL proposals had to resolve against the authorized
table and fail only the numeric outer aggregate check. The SQL paths
shared the same reminder. No retries for explicit refusals, unsupported
operations, unauthorized constructors, unresolved bindings, failed plans,
provider errors or wrong answers. We always used the revision when eligible.
No model text, errors or results were sent back. The two formats have
different checks and different costs despite equal maximum call counts.
One protocol requirement was missed. We saved prompt hashes, normalized
failure hashes and fixed rejection codes, but no individual hash of the
rejected response text. The text was discarded. We can verify the recorded
decisions and the corresponding requests, but cannot independently
reclassify every rejected expression or recover the missing hashes.
After scoring, we changed the [collector](../../../../packages/engine/trial/guided_rounds.py)
to hash rejected text before discarding it in future trials. The original
records remain unchanged. Only the exact archived batches can omit a
digest for a rejected response containing text. The prompt replay also
checks both frozen prompt batches against their recorded digests.

## Populations and transfer

The [synthetic generator](../../../../packages/engine/trial/guided_data.py)
splits mill postings across two one-to-one tables. For the nursery it
groups line items by movement before joining to the header. Each domain
had 312, 587 and 875 headers. The nursery had 947, 1,741 and 2,621 line
items. Each domain exposed 250, 470 and 700 records, removing 62, 117 and
175 respectively by location. Dates include ties and leap and year
boundaries. Negative adjustments and zeroes are included. Hold markers
match full LF-delimited lines. Documentation gaps distinguish null, empty
and ASCII whitespace from other characters.

The business writers supplied Python references. Separate readers wrote
[SQLite queries](references.json) without the Python. Both methods agreed
on all 180 figures from the first six populations and all 120 from four
additional populations. Agreement cannot rule out a shared interpretation
error. The sources differ physically but still expose the same nine event
roles. There is no evidence here about automatic join selection or new
logical shapes.

The [test-suite evaluation research](https://arxiv.org/abs/2010.02840)
motivated checking execution on multiple inputs. The sole constant, 29-22,
was 18 on every original population. A separate writer supplied sparse and
dense populations where that answer changed to 1 and 8. Every one of the
60 reference figures varied between those two populations.

The [stress check](stress.md) kept all final B proposals unchanged on
143 additional visible records. No original exact answer was lost.
Two previously wrong proposals happened to match both new populations,
guided 29-35 and LangChain 29-26. They still fail the original populations.
All five populations together therefore leave the B scores unchanged.
There were 398 additional SELECTs. Median and p95 in milliseconds were
39/69 guided, 34/77 native, 34/71 LangChain and 34/59 LlamaIndex.
See the [stress results](stress.json) and [observations](stress.jsonl).

## Measured latency and estimated spend

All 623 calls used the approved EU DataZoneStandard deployment of
`gpt-6-sol-2026-09-22`, reasoning effort none and a 1,200-token output
ceiling. Request indices follow the rotated schedule. Up to eight calls
were in flight, so physical start order can differ from index order.
No cached tokens or transport retries were reported. The fixed rates
were EUR 2.187685 per million input tokens, 0.218769 for cached input and
10.938426 for output. Model latency below sums the HTTP durations for each
question, including its correction in B. SELECT time covers only admitted
reads. Both latency columns give the median and p95 in milliseconds.

| Sample and path | Calls | Input | Output | Estimated EUR | Model ms | Reads | SELECT ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A guided | 76 | 75,553 | 4,263 | 0.211917 | 996 / 1,635 | 153 | 64 / 126 |
| A native | 76 | 48,421 | 6,116 | 0.172829 | 1,136 / 1,721 | 138 | 64 / 138 |
| A LangChain | 76 | 39,681 | 4,915 | 0.140572 | 947 / 1,906 | 150 | 64 / 135 |
| A LlamaIndex | 76 | 38,997 | 4,893 | 0.138835 | 992 / 1,621 | 153 | 61 / 140 |
| B guided | 79 | 78,662 | 4,605 | 0.222459 | 946 / 1,685 | 162 | 61 / 107 |
| B native | 81 | 51,962 | 6,592 | 0.185783 | 1,069 / 2,451 | 141 | 59 / 103 |
| B LangChain | 80 | 42,066 | 5,103 | 0.147846 | 959 / 2,012 | 147 | 58 / 104 |
| B LlamaIndex | 79 | 40,764 | 5,195 | 0.146004 | 980 / 1,759 | 147 | 58 / 116 |

A cost an estimated EUR 0.664153. B cost EUR 0.702092 including all 15
revisions. Together they add EUR 1.366244 before rounding. Peak exposure
including full reservations was EUR 1.520122 of 2. Estimated series spend
is EUR 7.206394 of 12. These are token estimates, not an invoice.
Different coverage, warming, queued work and the sequential reads limit
performance comparisons. Model and read measurements exclude application
overhead and are separate from planning latency.

## Audit and reproduction

The trial used Trino 484, memory catalogs and a dedicated container with
networking disabled and no mounts or published ports. The runner compared
all 2,840 original visible records and the 143 stress records with the
Python inputs. [Trino validation and distributed planning](https://trino.io/docs/current/sql/explain.html)
preceded each answer read. We recorded 3,724 distinct events on the main
run and a further 1,232 on the pressure sets. Eight planning errors for
LangChain 28-23 were EXPRESSION_NOT_AGGREGATE. None of the 512 observations
for unavailable cases reached planning. Audit records bind observed query
hashes, identities and catalogs. They cannot independently establish the
network configuration or raw table permissions. The container was removed.

Use [sample A](original.jsonl), [sample B](calls.jsonl), [source setup](setup.jsonl)
and [answer reads](reads.jsonl) with the [replay](../../../../packages/engine/trial/guided_score.py).
From `packages/engine` with its virtual environment active and the comparison
interpreter installed in the repository's `.engine/market-compare`, run
`python -B -m trial.guided_requests`, `python -B -m trial.guided_score`
and `python -B -m trial.guided_stress`. The [regression suite](../../../../packages/engine/tests/test_guided_events.py)
also runs without peer libraries. These replays use the stored observations
and independent references. They require no new model calls or execution
of saved model SQL.

Next test numeric ordering, explicit tie choices and consecutive-day
calculations. Keep known failures as regression cases. Require independent
questions and varied business structures before drawing broader conclusions.
