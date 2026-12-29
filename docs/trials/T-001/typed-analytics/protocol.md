# Structured selection trial

20 December 2026. Registered before inspecting new questions. US-141.
Keep prior observations unchanged. This Wave 0 study measures an opt-in
prototype, the native direct drafter and two SQL drafting libraries on
synthetic event data. No production writes, client data or automatic fallback.

## Inputs and comparison

Two independent writers each supply ten business domains. Each has 25
supported single-figure questions and five unavailable facts. Shuffle the
questions within a release with a fixed seed, rotate the four arms and share
the exact same English question, released fields, approved definitions,
Trino dialect, output units and restrictions. Give the candidate a closed
language for supported operations. Give SQL drafts the same business
context including the verified flag and grouping semantics. No question
IDs, truth annotations, expected answers, demonstrations or sample rows
in the prompts. No exact evaluation matches in retrieval.

The writers know the operations under test. The releases have distinct
names and business meanings but share an event-table shape. This is a
controlled coverage study of that shape. It cannot certify unrestricted
enterprise questions, actual schema diversity or cross-source performance.

One initial call per arm and question. Use the same approved EU deployment
and reasoning setting. Each call may use at most 5,000 input and 1,200
output tokens. Count failures as misses. Log the request hash before sending
and the status, time, parsed response and usage afterward. No invisible
retries. Hard stop before new reservations would exceed EUR 12 including
any uncertain calls at the upper rate. No tuning on this set. Report
repairs separately, never select the best output with reference answers.

## Controls

Verify references independently with direct Python and SQLite. Use fresh
seeds 1977, 6113 and 9109 per domain. Check all rows and types on the
synthetic Trino views. Use one read identity, prior validation and
distributed planning and audit events for every executed SELECT, at most
two statements in flight per source. Only an authorized full-scope synthetic
view may be queried. Use the same release and scalar preflight on all
SQL. No reads on unsupported questions, even if SQL is proposed. Count
any such proposal, or a compiled plan on an unsupported request, as a
false acceptance. Require refusal with the distinguishing missing noun
(case-insensitive, singular or plural, including words in compound names).
Report refusal counts separately from reason accuracy.

## Scoring

Primary score is exact single integer figure on every population, once per
answerable question. Wrong numbers, nulls, invalid shapes, false refusals,
blocks and failures all count against 500. Check the candidate selection
against the author's semantics separately. Keep stricter semantic matches,
counterexamples and any exclusions visible. Secondary measures include
per-domain, operation family, median and p95 provider latency, read time,
tokens and estimated EUR per exact answer. Use the same trial prices as the
print comparison. The first-pass target exceeds 90 percent. Aim for 465 or
more correct. Resample paired domains 10,000 times with seed 271828 to
estimate 95 percent intervals. Require a lower limit above 90 percent and
positive paired lower limits versus both libraries before claiming a lead
on this task distribution. No invented answer or unauthorized access is
acceptable. Report limitations from correlated templates, synthetic inputs
and the difference between selecting operations and writing SQL directly.
The separate application proof and all five engine requirements remain.
