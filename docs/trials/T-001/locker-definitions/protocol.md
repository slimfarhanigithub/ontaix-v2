# Which event and which location?

T-001, US-141. 20 December 2026 in Paris. Frozen before receiving the
business glossary, questions and reference instructions. The independent
author's ASCII packet is 2,406 bytes with SHA-256
`30428c2db17a834f85e13697ccf44f27bbca572007dc4bf98588d8da20863b7e`.

## Design

Use [the train study](../station-order/protocol.md) unchanged as the
source of the single-table ranking paragraph. Use its four paths,
native with and without that paragraph, LangChain Classic and LlamaIndex.
Keep the opt-in scalar validator for both native paths. The original
scores, release checks, model, wrapper formats and default prompts stay
unchanged. No repair, training examples or retries.

Run each path with two releases of the same synthetic `memory.ops.scans`
view. The only difference is the author's glossary attached to the Scan
concept. Publish neither release. Share identical catalog text across
paths within each condition. Keep all reference instructions, study IDs,
model outputs and data rows out of live prompts. Rotate the first path
and alternate which release comes first by question. Run the entire
schedule again in reverse order. No hidden follow-up conversation.
This gives 14 questions times two releases times four paths times two passes.

Use seeds 18047, 27259 and 90631. Each population includes duplicate
dates at both extrema, ID order unrelated to insertion, one-scan lockers,
lockers with multiple scans on a single date, both facilities and all
three results. Verify every generated row and column in network-isolated
Trino 484. Compute answers separately in Python and SQLite. Use
read-only scoped SQL only after validation and a distributed plan.
Do not plan unsupported cases. Reconcile the audit trail before scoring.

## Scoring and decision

A01 to A04 choose one scan then filter it. A05 and A06 restrict the
eligible scans first. A07 and A08 compare dates without needing to
choose a scan. A09 to A12 are two pairs that name a facility with
and without its field name. U01 and U02 ask for missing facts.

Credit a supported answer only for one finite integer matching on all
three populations. Report wrong figures and shapes, refusals, rejected
drafts and unavailable answers. Count unsupported SQL separately from
correct refusals that identify the missing fact. Also review every
unsupported response for extra claims that a released fact is missing.
Keep primary scores and these diagnostics separate. Measure changes
within each question and pass. Show both gains and losses. Report
opposite tie-break coincidences. Repetitions and paraphrases share
obvious dependencies. Do not pool these scores with earlier studies.

Check if the ranking paragraph gains ordered answers in both glossary
conditions with no lost controls, no new wrong figures and no new
unsupported proposals. Check independently whether the glossary gains
on the place questions without losing ordered or date-only answers
within each path. Neither result alone authorizes a production change.

## Cost and reporting

Use the approved EU deployment and the meter token rates. No more than
224 requests. No reasoning, reserve 5,000 uncached input tokens and
1,200 output tokens per request. Stop for service failure or before
exceeding a separate EUR 5.50 estimate. Report HTTP median and maximum,
input and output tokens, estimated EUR and read times separately.
