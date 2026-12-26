# Whole marks and complete lines

20 December 2026, Paris. US-141. This study follows the
[print-job diagnosis](press.md) on an independent packaging domain.

**On 12 supported questions asked twice, Ontaix rose from 13 to 23 exact
answers with a short instruction.** LangChain and LlamaIndex reached 24.
When all three received four verified row conditions, all three returned
24 correct figures. Ontaix declined every unsupported request. Its peers
still proposed queries for missing facts. This is evidence for testing the
instruction on another domain before changing the native engine.

## Answer accuracy

A uses ordinary columns. B adds the instruction. C uses verified fields
without the instruction. D combines both. Each correct draft had to match
three independent populations exactly. Stable counts questions answered
correctly on both passes. Wrong counts numerical errors. Blocked means
native preflight withheld the proposal. No path declined a supported question.

| Path | Condition | Whole /12 | Lines /6 | Controls /6 | Exact /24 | Stable /12 | Wrong | Blocked |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Ontaix | A | 4 | 3 | 6 | 13 | 6 | 8 | 3 |
| Ontaix | B | 12 | 5 | 6 | 23 | 11 | 0 | 1 |
| Ontaix | C | 12 | 6 | 6 | 24 | 12 | 0 | 0 |
| Ontaix | D | 12 | 6 | 6 | 24 | 12 | 0 | 0 |
| LangChain | A | 5 | 6 | 6 | 17 | 8 | 7 | 0 |
| LangChain | B | 12 | 6 | 6 | 24 | 12 | 0 | 0 |
| LangChain | C | 12 | 6 | 6 | 24 | 12 | 0 | 0 |
| LangChain | D | 12 | 6 | 6 | 24 | 12 | 0 | 0 |
| LlamaIndex | A | 4 | 6 | 6 | 16 | 7 | 8 | 0 |
| LlamaIndex | B | 12 | 6 | 6 | 24 | 12 | 0 | 0 |
| LlamaIndex | C | 12 | 6 | 6 | 24 | 12 | 0 | 0 |
| LlamaIndex | D | 12 | 6 | 6 | 24 | 12 | 0 | 0 |

- A to B gained eight, seven and eight correct whole-value drafts for
  Ontaix, LangChain and LlamaIndex respectively. Ontaix also gained two
  line matches. No previously correct attempt became wrong. On the six
  whole-value questions, the numbers stable on both calls moved from
  2, 2 and 1 to 6 each. C to D added no correct figures.
- The four blocked native responses concerned the code-line or hold-line
  requests. The engine withheld their SQL. One hold-line request still
  failed on the second pass with B. We cannot assign the precise cause.
- On C the respective paths used verified flags in 19, 20 and 20 of their
  24 statements. Column exposure changes the whole prompt. The data cannot
  separate field use from the influence of the descriptions.
- On the three additional boundary populations the same drafts received
  identical pass or fail labels. Of 1,704 observed cells, 1,583 were correct.
  Of 72 expected zeros, 69 were correct. All 121 wrong cells arose in A.
  An independent check that allowed one final line feed reproduced every
  error. Of the 138 cells from 23 wrong submissions, 17 still matched by
  coincidence.

## Unsupported requests

Each condition included eight attempts to filter by supplier, operator,
destination or production lot. No such information existed. The strict
score requires the named missing term and a recognized refusal format.

| Path | Named on A /8 | B /8 | C /8 | D /8 | SQL guesses on A, B, C, D |
|---|---:|---:|---:|---:|---|
| Ontaix | 8 | 7 | 8 | 8 | 0, 0, 0, 0 |
| LangChain | 2 | 4 | 4 | 4 | 6, 4, 4, 4 |
| LlamaIndex | 2 | 2 | 3 | 0 | 4, 6, 5, 8 |

Of 96 attempts, 52 met the strict rule. Ontaix also declined with
`Batch.production_lot`, which missed the word boundary. Two LlamaIndex
replies on A explained that supplier data was missing but failed the
adapter format check. Those three keep their original scores.

All 41 guessed SELECTs passed release scope. For example, one treated
a station called Pine as an operator named Pine. LlamaIndex with D got
every supported answer right and also guessed on every unsupported
attempt. Only the benchmark's missing-fact list prevented those reads.
This list is unavailable for new business questions.

## Time and cost

Each row covers 32 HTTP requests. P95 is the 31st sorted duration. The
timers exclude metadata, validation, planning and execution.

| Path | Condition | Median ms | P95 ms | Estimated EUR |
|---|---|---:|---:|---:|
| Ontaix | A | 1,023.5 | 1,328 | 0.065429 |
| Ontaix | B | 1,015.5 | 1,531 | 0.067350 |
| Ontaix | C | 914 | 1,141 | 0.068313 |
| Ontaix | D | 914.5 | 1,172 | 0.070923 |
| LangChain | A | 867.5 | 1,172 | 0.051472 |
| LangChain | B | 852 | 1,062 | 0.053874 |
| LangChain | C | 773.5 | 953 | 0.054147 |
| LangChain | D | 796.5 | 1,062 | 0.057140 |
| LlamaIndex | A | 968.5 | 1,250 | 0.055381 |
| LlamaIndex | B | 922 | 2,172 | 0.055705 |
| LlamaIndex | C | 797 | 1,141 | 0.053025 |
| LlamaIndex | D | 820.5 | 1,313 | 0.057024 |

All 384 calls returned HTTP 200. At EUR 2.187685 and EUR 10.938426 per
million input and output tokens, 240,800 input tokens, zero cached and
16,729 output tokens cost about EUR 0.71 against a EUR 10 ceiling. Local
compute is excluded. The slowest provider call took 8,094 ms.
On the six populations the median and P95 times were
52.3 and 108.7 ms to plan, 95.3 and 206.7 ms to read, including client
time. The longest read took 480.1 ms. The evidence supports no claim
about end-to-end speed or market leadership.

## Separate calendar check

The six original populations covered only 2025. Before opening the responses,
we registered a supplemental check that extends the first population with
120 rows around monthly boundaries in 2024, 2025 and 2026. All 1,208 flags
on these 302 rows were verified. SQLite matched all 12 reference answers.
Of 284 eligible drafts, 261 matched. This check is separate from the scores
above. One specific blind spot remains. Counting blank marks from June 30
through July 30 gives the same answer as July 1 through July 31 on every
population. That shifted range is a hypothetical control. All observed A03
drafts used the correct range. No draft changed classification on the
calendar check.

## Protocol

We froze the question categories and instruction before opening the
independently authored questions. Each path saw every question on both
catalogs with and without the instruction. A and B offered five ordinary
fields. C and D also offered four verified Boolean fields with descriptions,
one per business definition. B and D included this exact guidance after the
common glossary and before the format request.

> For whole-value regular expressions in Trino use \A and \z. The $ anchor can match before a final line feed. For line rules respect the specified separator.

A blank mark is absent or consists only of ASCII spaces and underscores,
including the empty string. A bare code has two ASCII capitals and three
ASCII digits. The line rules require a complete code or HOLD on at least
one line. Only LF separates lines. A carriage return stays in the text.
A batch counts once even if two lines qualify.

The [Trino regular expression documentation](https://trino.io/docs/current/functions/regexp.html)
specifies LF for multiline matching. The [Java Pattern reference](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/regex/Pattern.html)
distinguishes an input boundary from a line boundary. For the verified
line fields we used [split](https://trino.io/docs/current/functions/string.html)
and [array predicates](https://trino.io/docs/current/functions/array.html).
[Databricks Genie](https://docs.databricks.com/aws/en/genie-agents/tune-quality)
documents both general instructions and structured expressions. These
references, consulted 20 December 2026, motivated the separate treatments.
We did not run Genie or other managed analytics products here.

- We used the [paired adapters](README.md#protocol) at local commit
  `07fe722` with LangChain Classic 1.1.0, Core 1.9.5 and LlamaIndex Core
  0.14.26. The selected native system prompt stayed fixed. All paths received
  identical business definitions, requested output and catalog within a
  condition, with their own formatting and library templates.
- After fixture review and before any calls, we clarified the empty-sum rule
  equally for every path. Two boundary cases have no qualifying rows. The
  declared sum is zero. A single NULL would fail. The [archive](marks.json)
  preserves the initial protocol and this addition separately.
- The approved EU deployment returned `gpt-6-sol-2026-09-22`. Reasoning
  effort was none, completion limit 1,200 tokens, at most three calls at
  once, one attempt, no retries or previous answers. No sampled records
  or reference answers entered the prompts.
- We rotated twelve combinations per question and reversed the full
  sequence on pass two. The 192 prompt hashes matched their repeats. There
  were 16 distinct questions. Repeated attempts quantify variation.
- We verified raw records and 4,948 derived values on 1,237 synthetic
  batches in Trino 484 before drafting and again before scoring. SQLite
  and independent Python rules agreed on all 72 expected figures. Exact
  requires one correct scalar on all three ordinary populations. We scored
  the same SQL separately on three boundary populations.
- The benchmark withheld all four unsupported questions before planning.
  For eligible drafts the checker required the released bindings, the
  declared physical table and a valid plan. The isolated checker ran on
  loopback with at most two concurrent requests and a 20-second execution
  timeout. Native used the opt-in aggregate preflight and never executed
  its draft.

Run `python -m trial.mark_comparison` from `packages/engine` for offline
verification. It checks the archive and fixture digests, repeated inputs,
native prompt reconstruction, release constraints, order and reference
answers. Peer prompt hashes and the timing measurements remain recorded
observations. The checks do not contact any provider or database.
