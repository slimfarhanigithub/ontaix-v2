# Does an instruction about a single event cause errors on other questions?

T-001, US-141. 20 December 2026 in Paris. Freeze before receiving the
questions and rules. Their independent author supplied the digest
`cc8db76827c5ba19defc3a8ecd30d77d58cea28137d225fccec805ed4a55cf29`
for 3,738 ASCII bytes. A separate author supplies the input generator.
A third author sees the questions alone and transcribes them for SQLite.
Check the answers independently in Python before scoring any proposal.

## New release

One row per firing in memory.ops.firings. Firing ID is unique. The other
fields are Kiln ID, Firing date, Outcome (Passed P, Cracked C, Rejected R),
Pieces and Batch cost cents. All numeric fields are integers. Use fresh
synthetic populations of 17, 71 and 179 kilns, seeds 12473, 43867 and
95713 respectively. Include ties, single dates, missing outcomes, zero
amounts, repeated amounts and shuffled identifiers. Verify source rows
and column types on each population in isolated Trino 484.

Four questions choose before testing the outcome. Two restrict outcomes
before choosing. Four require multiple events, four are ordinary controls
and four need a missing fact. All supported answers are single integers.
No rate or string-matching prompt changes in this test.

## Equal inputs and budget

Repeat the [first-attempt design](../station-order/protocol.md) using
the same opt-in scalar validator on both native paths. The only change
to the candidate is the same instruction as before.

> When you need other fields from one chosen event per entity, use ROW_NUMBER() OVER (PARTITION BY the entity key ORDER BY every requested sort key in its own direction) in a subquery, then select rank 1. Restrict eligible events before ranking. Test properties of the chosen row after ranking. Do not join back to the same table.

Compare both native paths with LangChain Classic and LlamaIndex on the
same visible catalog, question and common instruction. Retain each
adapter's required output format. Rotate starts across four paths and
reverse the complete first pass for 144 first requests. Never send
reference instructions, answers, sample rows or task IDs to the model.

Run a separate [paired correction](../visit-corrections/protocol.md)
for every supported ordinary native first proposal that fails the
release check for an unapproved link from firings to itself. Do not
select on the correct answer. Reproduce the first prompt and refusal
through the two-attempt adapter. Both second attempts receive the same
synthetic draft and rejection. Only the candidate appends the paragraph
above. Alternate which runs first. No additional call on any other
outcome. No third attempt. Keep the two analyses separate.

Use only the approved EU deployment and [rates](../meter-order/README.md#time-and-usage).
Reserve at most 5,000 uncached input tokens and 1,200 output tokens
per call. Up to 144 first calls within EUR 3.50 and 56 corrections
within EUR 1.35. No retries on service failures. Stop the run on a
provider failure. Record status, timing, token counts, parsed proposals
and the request hash. Require all advertised budgets before sending.

## Checks and decision

Apply the release and physical source checks to SQL before planning.
Withhold every unsupported request. Validate and obtain a distributed
plan for every admitted read. Match event identities, input catalogs
and queries on all populations. Require one exact integer across the
three populations. A correct refusal must identify the missing noun.
Count unsupported SQL as a false acceptance. Report additional claimed
gaps, false refusals, rejections, outages, wrong figures and shapes.
Report median and maximum times and estimated costs.

For further evaluation require a net first-attempt gain on the first
six questions in both passes, no lost correct answer, no new wrong
number or shape, no lost correct refusal and no increase in false
acceptances. The correction path must gain at least three, lose no
correct answers and add no wrong numbers, wrong shapes or false
refusals. If no multi-event self-link is available for paired correction,
report that coverage gap. No default change follows. The two passes
repeat the same questions and do not estimate market-wide performance.
