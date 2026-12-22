# Selection of a business output and typed operands

22 December 2026 in Paris. This **native development test** uses known
requests. The five applications retain their original
[blind](../semantic-five/results.md) and [wording](../role-five/results.md)
results. No peer prompts will be retried.

## Decision and risks before dispatch

Test whether choosing the requested measure independently of the filter
grammar can recover exact answers, including for different phrasings of
one task. Keep the whole [21-request bank](../relational-clauses/language-questions.json)
in file order, then all 15 [wording originals](../role-five/questions.json)
and their three native timing repeats. There are 30 original calculations
and six requests for unavailable facts. The inputs were visible during
development. Related wordings and populations are correlated.

Proceed to a new five-way development comparison only if at least
18/30 original calculations, including at least six of the last 12, are
exact on all nine populations, with successes in all three releases.
Also require at least four of six correct named refusals, including two
of the final three, no attempts on unavailable facts and no wrong figures
on any read including repeats and witnesses. Never grant points for the
repeats. A pass cannot qualify this configuration for deployment.
The original blind threshold and independent confirmation still apply.

## Approach

The previous reader could not offer a calculation on 11 of 12
wording requests. The [new adapter](../../../../packages/engine/trial/mention_path.py)
always asks the model which quantity is requested, what specific fact
is unavailable, or whether the request is unclear. It receives the
original question and released schema. In parallel, the typed readers
bind conditions, signs, comparison operands and event roles from
release-linked mentions. Any disagreement, ambiguous reading, omitted
dependency or unsupported operation must withhold the query. Only a
typed compiler can emit SQL. A model's choice cannot change a clause,
enter SQL or authorize a read. Use the same admission path as the
previous five-way trial.

The readers are limited to flat sums and counts, entity comparisons
and a subset of calendar conditions. The classifier can identify
a request for distinct locations or dates but the readers currently
withhold these outputs. The three multistage rankings and an unlinked
event synonym have no candidate. Before inference, supplying each
proposed output directly to the authorization check yielded 26 possible
numerical admissions on the 30 originals and none on the six unavailable
facts. This check is a ceiling. It does not evaluate the model or any
answer. Unseen grammar and ambiguous grouping remain risks.

[RAT-SQL](https://aclanthology.org/2020.acl-main.677/) studies the
relationship between schema linking and generalization.
[RESDSQL](https://arxiv.org/abs/2302.05965) separates schema linking
and structural prediction. Both motivate testing a separation of
concerns. Our deterministic readers and constrained output selection
differ from those trained models. Sources checked 22 December 2026.

## Fixed controls

* Seal all [requests](requests.json) before generation. Require 39
  positions, 36 distinct hashes and no overlap with the original
  prompts. Use one offline Qwen3 4B Instruct 2507 Q4_K_M inference
  per position, 512 new tokens, 8,500 bytes, temperature zero, seed 42,
  structured decoding, no retries, examples from the bank, reference
  labels, fixture rows or execution feedback. No paid calls.
* Keep all 39 jobs, including errors, blocked proposals and abstentions.
  Missing requests use the original named-fact matcher. Count attempts
  even if blocked. Withhold all such requests from execution. Preserve
  all prior scores.
* Use the original synthetic populations, independent Python and SQLite
  [answers](../semantic-five/targets.json), eight regular populations
  and a nonzero witness for each calculation. Run only authorized
  statements after both planning checks in an isolated Trino 484
  environment. Require an audited event for every read. A calculation
  must return all nine exact figures. Report wrong figures, failures,
  repeats, timing, tokens and hosted cost. Keep private captures and
  sent markers on the study machine.
