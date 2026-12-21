# Semantic planning comparison

21 December 2026 in Paris. Freeze this candidate before any new question
author sees the assignment. Measure the path from an original English
request to an authorized result or a specific, justified refusal.
The [previous five-way trial](../grounded-five/results.md) remains
unchanged. Its 90 valid JSON replies included zero correct native
answers and zero justified refusals across five applications.

## Design and evidence

[Schema linking in RAT-SQL](https://aclanthology.org/2020.acl-main.677/),
[selection in CHASE-SQL](https://arxiv.org/abs/2410.01943) and
[ambiguous and unanswerable questions in PRACTIQ](https://arxiv.org/abs/2410.11076)
informed this experiment. Sources checked 21 December 2026. They motivate
testing field alignment, checking a candidate separately from constructing
it and distinguishing unavailable facts from ambiguous calculations.
No published model result predicts the performance of this implementation.

* The [native path](../../../../packages/engine/trial/semantic_path.py)
  links English phrases against the authorized release, resolves the
  requested quantity, and tries to construct one typed calculation.
  It can express row conditions, per-group eligibility and signed totals,
  first/last and bounded date relationships and selected rankings including
  all tied leaders. Only the platform compiler constructs native SQL.
* The model gets the original question, glossary, catalog and a plan if
  one exists. It can accept that calculation, name an unavailable fact
  or skip. A missing plan cannot be accepted. A named refusal needs
  supporting unresolved words in the question. A refusal earns credit
  only under the independent registered whole-reason check. The plan
  and every dependency are checked again on collection. No automatic
  SQL generation fallback, execution feedback, second call or correction.
* English phrase matching may miss unseen expressions or misunderstand a
  modifier. The reviewer model can endorse a wrong plan. The refusal
  check can reject valid synonyms or admit an irrelevant phrase. Keep
  every failure in the denominator. The implementation remains a local
  Wave 0 experiment with no change to ordinary Ask or the release gate.

As a compiler diagnostic, force an explicit accept on the previous
15 questions. All three unsupported requests stayed blocked. All 12
other plans agreed with both references on all eight previous populations
and their independent nonzero witnesses. The [archived events](controls.jsonl)
cover 108 authorized reads including both Trino plans and 757 verified
events in total. Run the
[offline test](../../../../packages/engine/tests/test_semantic_controls.py)
to verify the requests, references and audit. No model was used for this
check. It earns no end-to-end accuracy credit.

## Precommitted comparison

Retain the [grounded protocol](../grounded-five/protocol.md) and its
[portable basis](../portable-five/protocol.md), including call limits,
release scope, eligibility, authorization, read checks and scoring, with
these changes.

1. Use the [new adapter](../../../../packages/engine/trial/semantic_five.py).
   All five applications get the same authorized facts and original
   English. Native gets the typed verification task above. LangChain,
   LlamaIndex, Haystack and Pydantic AI keep their previous installed
   SQL handlers and JSON format. A separate offline check reproduced all
   72 prior peer request hashes. These are application comparisons with
   different prompts. The two identical peer prompts remain correlated.
2. Keep the three synthetic vocabularies and two relational shapes. Generate
   fresh synthetic populations independently of the questions. Include
   eight primary populations per vocabulary and a separate counterexample
   population with a nonzero result for each numerical request. Keep
   denied data outside every read. No access to rows for any model.
3. Commission three independent question authors with no access to the
   planners, previous wording or populations. Keep the four numerical
   families and one missing fact per release. Test new structures and
   explicit scope, tie, timing and empty-result semantics. Reject exact
   normalized duplicates against all prior five-way banks, the integer
   questions and calibration. Freeze the questions and independent Python
   and SQLite answers, witnesses, missing names, source hashes and all
   90 request identities before generation.

Rotate all five configurations. Use a single local Qwen3 4B Instruct 2507
Q4_K_M call per position, 512 new tokens, 8,500 request bytes, structured
decoding, no retries or tools. Include 15 originals and three repeats per
application. Withhold all attempted answers on missing facts. Count them
as false acceptances even on rejection. Require every one of the eight
authorized results to match for numerical credit. Keep the witnesses
separate. Report errors, abstentions, wrong figures, repeat behavior,
latency, tokens and cost. No hosted calls.

Require at least 14/15 correct, strict wins over all four applications,
no false acceptances, no wrong figures, and no witness failures on
admitted numerical originals. Require a second fresh independent
confirmation before any readiness claim. This study cannot establish
market leadership, generalization to arbitrary schemas or live DAX
correctness. All five original T-001 criteria still apply.
