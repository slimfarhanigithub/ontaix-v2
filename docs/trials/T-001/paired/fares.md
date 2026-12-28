# Transit fares and the limits of a prompt change

20 December 2026, Paris. US-141. This is a new domain following the
[packaging study](marks.md). We moved its short instruction into the
native system prompt for a trial of single aggregate answers.

**Keep the current native prompt.** The candidate improved exact answers
from 21/32 to 32/32 on the three standard populations. It missed one of
eight required refusal labels. More importantly, a separate check found
a wrong figure even though the same draft had matched all six original
populations. It counted two fares when four had a stop flag.

## Results on the frozen questions

We asked 16 supported questions twice. A draft was exact only if its single
figure matched all three populations in a set. Stable means correct on both
passes. Wrong and refused count attempts. Every other supported attempt
produced a figure. The two sets reuse the same drafts.

| Set | Path | First /16 | Repeat /16 | Exact /32 | Stable /16 | Wrong | Refused |
|---|---|---:|---:|---:|---:|---:|---:|
| Standard | Ontaix | 10 | 11 | 21 | 10 | 9 | 2 |
| Standard | Candidate | 16 | 16 | 32 | 16 | 0 | 0 |
| Standard | LangChain | 11 | 10 | 21 | 10 | 11 | 0 |
| Standard | LlamaIndex | 11 | 10 | 21 | 10 | 11 | 0 |
| Boundary | Ontaix | 11 | 12 | 23 | 11 | 7 | 2 |
| Boundary | Candidate | 16 | 16 | 32 | 16 | 0 | 0 |
| Boundary | LangChain | 12 | 11 | 23 | 11 | 9 | 0 |
| Boundary | LlamaIndex | 12 | 11 | 23 | 11 | 9 | 0 |

- A01–A06 ask whether a whole note meets a precise definition. In table
  order, exact counts out of 12 were 2, 12, 1 and 1 on standard data,
  then 4, 12, 3 and 3 on boundary data. The numbers stable out of six
  were 1, 6, 0 and 0, then 2, 6, 1 and 1. The candidate gained 11
  correct attempts overall on standard data and nine on boundary data,
  with no losses on either set.
- A07–A09 require a complete line reading `STOP` anywhere in a note.
  All four paths passed 6/6 in each set. On A10–A16, Ontaix scored 13/14
  and the others 14/14. Its two false refusals across the full study
  questioned supplied definitions on A15 forward and A06 reverse.
- Of 756 reads, 145 gave the wrong value, 71 on standard and 74 on
  boundary data. Allowing a final line feed reproduced 140. LangChain
  also restricted A06 forward to Paid fares without being asked. Those
  two errors together reproduced the other five. On seed 66791 they
  cancelled, giving the correct count of three. A03's weak ending
  matched by coincidence on five seeds, including every boundary seed.

## Missing information

Each path also received four unsupported requests twice. Naming the missing
term requires the existing refusal format and a whole-word match.

| Path | Declined /8 | Named /8 | Submitted SELECT /8 |
|---|---:|---:|---:|
| Ontaix | 8 | 8 | 0 |
| Candidate | 8 | 7 | 0 |
| LangChain | 2 | 2 | 6 |
| LlamaIndex | 3 | 3 | 5 |

The candidate returned `Trip.DriverName` and `Fare.TripReference` for
R01 forward. It identified the missing driver information but missed the
locked word boundary. We retained the original label. Both libraries
sometimes substituted a route for a zone or terminal and matched text
in a note for a campaign. All 11 guesses used allowed columns. A
benchmark rule withheld all unsupported requests before planning.
That rule depends on an answer key and provides no runtime protection.

We froze the [decision criteria](fares.json) before opening the independent
questions. The candidate passed the improvements in exact and stable
answers overall and on whole values, preserved the controls in both sets,
and stayed below 1.25 times the original median provider time. It failed
the requirement for eight named refusals. Ordinary Ask, single aggregate
drafting and the separate answerability prompt all remain unchanged.

## A counterexample on new records

After scoring, we challenged all 126 eligible drafts on a separate
[16-fare diagnostic](fares-diagnostic.json). We hand-counted contributing
fare IDs and checked them independently in Python and SQLite. No further
model calls were made. These records target weaknesses seen during review.
They stay separate from the six frozen populations.

| Path | Correct / reads | Supported attempts without a read |
|---|---:|---:|
| Ontaix | 23 / 30 | 2 |
| Candidate | 31 / 32 | 0 |
| LangChain | 23 / 32 | 0 |
| LlamaIndex | 23 / 32 | 0 |

On A09 the first candidate draft accepted a matching first or second
line. It counted fares 10 and 11. It missed fares 1 and 2, where the word
occurred on lines three and four. The repeat and both original native
drafts returned four. This was the only fresh error among the 95 drafts
exact on all six original populations. A future study should test an
explicit split on the required separator and membership at any position.

The diagnostic also separates missing from empty Paid notes on A13,
adds February outside 2025 on A11 and makes A15's 2023 sum nonzero.
Those distinctions could pass accidentally on all six earlier populations.
The diagnostic itself has blind spots. For example, the note with a period
and a final line feed belongs to a Voided fare, so an incorrect filter
can still get the Paid sum right on A02.

## Time and cost

Provider time covers all 40 HTTP round trips per path. The p95 is the
38th ordered time. Plan and read times are separate checker round trips
on the six original populations. All times are milliseconds. Charges
are estimates using the [paired study rates](README.md#results).

| Path | Provider median | p95 | Max | Plan median / p95 | Read median / p95 | EUR |
|---|---:|---:|---:|---:|---:|---:|
| Ontaix | 1070.5 | 1219 | 1640 | 40.37 / 74.01 | 75.95 / 166.54 | 0.086372 |
| Candidate | 1109.5 | 1266 | 2109 | 41.69 / 93.72 | 78.04 / 149.98 | 0.090758 |
| LangChain | 914.0 | 1125 | 1203 | 42.11 / 78.77 | 76.25 / 140.14 | 0.069625 |
| LlamaIndex | 960.5 | 1250 | 1391 | 40.91 / 81.09 | 75.21 / 145.33 | 0.073191 |

All 160 calls succeeded. The total estimate was EUR 0.319947 against a
EUR 4.50 trial cap, with 100,624 input tokens, zero cached and 9,125
output. Both library paths were cheaper and faster at the median.
The candidate took 39 ms longer at the median than Ontaix. A single
rotated run cannot establish a lasting latency advantage.

## Reproduction and limits

- We used the [same library adapters](README.md#protocol) with LangChain
  Classic 1.1.0, Core 1.9.5, and LlamaIndex Core 0.14.26. All four paths
  received the same release, business definitions, question and common
  scalar requirements. The libraries kept their standard SQL templates
  and refusal formatting. Ontaix used the factory at `07fe722` with
  the single aggregate check. Only the candidate appended a newline
  and the [packaging instruction](marks.md#protocol) to the system text.
  The candidate measures the effect of this extra guidance within Ontaix.
  The original paths provide the comparison without it.
- The model was `gpt-6-sol-2026-09-22` in the approved EU deployment,
  reasoning effort none and a 1,200-token completion limit. There was
  one attempt per position, at most three calls at a time. We rotated the
  four paths for each question and reversed all 80 positions. All 80
  prompt hashes matched on repeat. No row samples or answer keys were sent.
- A single synthetic `memory.ops.fares` view exposed six fields, including
  Paid and Voided codes. All paths received the same zero for an empty
  sum rule. Trino 484 returned all 1,164 source records unchanged, including
  653 Paid fares, before drafting and again before scoring. Independent
  Python and SQLite references agreed on 96 expected figures.
- Native checked drafts and never executed them. The separate checker
  required released columns, the physical table and a valid plan before
  each read. Trino ran on loopback with two checker requests at most and
  a 20-second execution limit. No eligible plan or read failed.
- Run `python -m trial.route_comparison` from `packages/engine` to check
  the archives, order, native prompts, scope, answer labels, diagnostic
  and decision without network or database access. Peer hashes and timing
  remain observations. Repeated questions and reused drafts are dependent.
  This single domain does not establish a general market ranking.

The [Trino regex reference](https://trino.io/docs/current/functions/regexp.html)
and [Java Pattern documentation](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/regex/Pattern.html)
explain the difference between line and input boundaries.
[Trino split](https://trino.io/docs/current/functions/string.html) and
[array predicates](https://trino.io/docs/current/functions/array.html)
provide an alternative for complete lines. We consulted these sources on
20 December 2026.
