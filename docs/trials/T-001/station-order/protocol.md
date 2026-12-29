# Selecting one stop on a tied date

T-001, US-141. Frozen 20 December 2026 in Paris before receipt of the
questions and reference instructions. The independent author supplied
a SHA-256 digest of `c05750fc266a25787868629f706080d18fd540b93cc56756a329c9d59e009e0f`
for 2,633 ASCII bytes. This study follows the [meter trial](../meter-order/README.md).
Keep all archived scores, prompt defaults and relationship checks.

Compare native with the same opt-in scalar validator in two configurations,
LangChain Classic and LlamaIndex. Only the native candidate adds the
following paragraph after the existing system text.

> When you need other fields from one chosen event per entity, use ROW_NUMBER() OVER (PARTITION BY the entity key ORDER BY every requested sort key in its own direction) in a subquery, then select rank 1. Restrict eligible events before ranking. Test properties of the chosen row after ranking. Do not join back to the same table.

All four get identical catalog text and user question, the same common
instruction, and the same output format per adapter as for meters.
Use one attempt. Rotate starts across four arms for 12 questions,
then reverse the whole order. Use the same EU deployment with no
reasoning, at most 5,000 input and 1,200 output tokens. Limit 96 calls,
no retries, EUR 2.40 maximum estimated spend, stop on service failure.

Use only the synthetic memory.ops.stops release. Stop ID is the unique
positive integer key. Train ID, service date, disposition, passenger
count and depot are the other fields. Use T, C and L for On time,
Cancelled and Late. No sample values, references or identifiers of
tasks in the model input. Use seeds 61417, 67211, 70459. Include
ties in both directions, singleton trains, both depots, ordinary and
zero passenger counts, and nonzero counts on some cancelled stops.

Four questions choose then test, two restrict before choosing and
four require no ranking. Two require missing facts. Check numerical
answers using two independent calculations. Verify every generated
row and physical column through isolated Trino 484. No planning on
unsupported questions. Scope and plan before every execution, and
require one exact integer across all three seeds. Record paired changes,
wrong shapes, wrong answers, false acceptances, named refusals,
rejections, HTTP median and maximum times and estimated cost.
Report all outcomes including regressions. Consider further independent
testing only if the candidate gains on ranked questions in both passes,
loses no previously correct controls or refusals and adds no false
acceptances. A positive result here alone cannot justify promotion.
