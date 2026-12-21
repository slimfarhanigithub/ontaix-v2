# Portable five-way trial protocol

21 December 2026 in Paris. Freeze this version before asking independent
authors for questions. Assess one original question through its final
authorized data result or justified refusal. Keep each previous evaluation
intact. No results from this study can be used to revise its own candidate.

## Decision and rationale

[The prior run](../group-five/README.md) tied LangChain at 3/15.
The English heuristic never offered the comparison operations and
misclassified three answerable subjects as missing. Even a query that
passed all six original data checks failed on different rows.

This candidate asks for a typed operation in the first and only
response on every eligible native question. The model may select a
filtered total, a comparison, a short pipeline, a named missing fact
or an abstention. There is no model-authored SQL on this native path.
Only fields and values on the authorized release may be bound.
Compilation includes the visible parent relationship where needed,
distinct counts at a declared grain and wide sums before aggregation.
Invalid operations and unsupported semantics receive no fallback call.

[IRNet](https://aclanthology.org/P19-1444/) motivates testing a
separate representation for a question before generating SQL.
[Zhong, Yu and Klein](https://aclanthology.org/2020.emnlp-main.29/)
motivate checking the same proposed query on several populations.
Ontaix uses its own typed contracts and synthetic populations.
Neither paper establishes this candidate's performance.

## Setup

Use the [original five-way limits](../end-to-end-five/protocol.md)
and [installed adapters](../five-frameworks/README.md). One local
Qwen3 4B Instruct 2507 Q4_K_M call, 512 new tokens, 8,500 request
bytes, no tools, grammar forcing, retries, repair or examples.
The catalog, glossary, raw question, model, cost limit, opportunity
count, admission policy and Trino plans are shared. Haystack and
Pydantic AI receive the same prompt. Native adds the field mapping
and operation grammar derived from those facts. The peers retain
their SQL or refusal prompts and handlers. SQL can express some
operations the typed grammar cannot. Keep all such misses.
The unit of comparison is the configured application path.

Use [three synthetic releases](../../../../packages/engine/trial/portable_fixtures.py)
with different field names, value dictionaries, event meanings and
flag definitions. There are two logical shapes, events alone and
events with one released parent link. Claims about arbitrary schema
transfer, other models or Power BI would need separate evidence.

## New questions and truth

Commission one author per release with only its authorized vocabulary
and definitions. Each supplies four scalar integer questions and one
unavailable-fact question, indexed 0 to 4. Require a filtered aggregate
with multiple conditions, a distinct or grouped comparison, a time
or ordering question and a multi-step composition. Include questions
that depend on both sides of the relationship. No wording examples,
choice menus, earlier answers, fixture rows or implementation access.
Avoid accidental ambiguity about grain, ties, empty results or units.
Keep every in-scope question regardless of what the candidate supports.
Require exact normalized text freshness against all previous five-way
and integer question sets. Log any invalid or duplicate inputs before
inference and preserve their exclusion reasons.

Two independent authors must compute Python and SQLite references on
all eight authorized populations per domain. Require exact agreement on
96 targets, including empty, sparse, dense, tied, denied and signed cases.
Before inference, identify all constant target vectors. Require an
additional independently prepared counterexample set with at least one
nonzero witness per numerical question across the full fixture collection.
Pre-register the counterexample rows and outcomes. Keep this check
separate from the eight primary populations. A question remains in
the denominator even if all eight primary values are zero.

A separate reviewer must freeze each missing concept and its accepted
names, including plain unit and wording alternatives where appropriate.
Use the same whole-reason matcher as the [previous study](../group-five/protocol.md).
No retrospective expansion of accepted wording. Report any plausible
rejected phrasing separately. No proposal on missing facts may execute.
An attempted proxy counts as a false acceptance even when blocked.

## Execution

* Lock the candidate commit and hash the code, releases, prior question
  history, questions, reference functions, counterexamples, missing names,
  schedule and all rendered request fingerprints before dispatch.
* Rotate all five arms over 15 originals. Then repeat index 2 once on
  each release with identical messages. Reuse exclusive dispatch markers
  and capture verification. Preserve 90 positions, including any lost
  in-flight call. Never repeat a dispatched request.
* Reconstruct all requests through the installed handlers. Require the
  same order and exact hashes. Verify the decision file hash and order
  independently when replaying. No answer key may enter generation.
* Require the common scope and binding checks, verified synthetic views,
  both live Trino plans and a unique audit event for each operation.
  Preserve authorization, read-only identity and isolated networking.
  Any disagreement, lost audit or unresolved read stage blocks qualification.
* Credit a numerical question only if every one of its eight results is
  correct. Refusals require the right missing concept and no attempted
  answer. Every other outcome is a miss. Report all attempts, withheld
  and admitted proxies, wrong figures, failures, repeat text and result
  stability, paired wins, inference and decision timings, plans and reads,
  tokens and cost. No repeated question or extra input adds credit.

Require at least 14/15, strict superiority to each peer, zero false
acceptances, no wrong figures and no failed counterexamples for admitted
first numerical answers. A qualifying result requires a second, broader
fresh independent holdout before readiness. No hosted spend. No change
to ordinary Ask or the Wave 0 gate.
