# Clause planning diagnostics

21 December 2026 in Paris. **Reject for new inference.** The compiler
can now reproduce 30 of 36 previously seen calculations with forced
acceptance, but it found no plan for 18 independently reworded requests.
These are unscored development checks. The [last full five-way result](../semantic-five/results.md)
stands at 0/15 for Ontaix. The ordinary Ask path is unchanged.

## What changed

The [planner](../../../../packages/engine/trial/relation_path.py) resolves
the requested output and checks the scope of each clause against the
release. It covers row filters, grouped counts and comparisons, and
more calendar relationships. For example, a work order can qualify by
its authorised amount before joining the operations. The
[compiler](../../../../packages/engine/trial/relation_program.py)
binds this amount as a parameter in the already scoped parent query.
The amount cannot then be summed once per operation. The final query
still needs the shared admission checks and both Trino plans.

The release distinguishes the status of an operation from an order
status and the service region of an order from a workshop location.
Independent review found 12 cases involving those distinctions,
contradictory status values and filters with incompatible scope. The
reproductions now block. A missing identifier written with underscores
still needs a matching unavailable business term. Reassessing the
previous native replies offline recovered two relevant identity names
and rejected a false claim that credits were missing. The reply naming
the request day for an approval question still fails. That exercise
cannot earn new credit. The original model saw different prompts.

## Closed data

The [control runner](../../../../packages/engine/trial/relation_controls.py)
injected a fixed approval for every question, including unavailable
facts. No inference ran. Each accepted calculation was executed on eight
primary populations and one separate witness. The three closed banks
kept their original questions, synthetic data and reference answers.

| Prior bank | Calculations with a plan | Exact cells / reads | Missing facts with a plan |
|---|---:|---:|---:|
| Portable | 9/12 | 81/81 | 0/3 |
| Grounded | 12/12 | 108/108 | 0/3 |
| Semantic | 9/12 | 81/81 | 0/3 |

Six unsupported multistage calculations had no plan. Each of the 30
admitted questions had at least one nonzero result. 127 of 270 results
were zero. The first two studies shared their primary inputs. There
were 57 domain and snapshot pairs, with 54 distinct combinations of
domain and visible contents due to repeated empty populations.

The isolated Trino 484 coordinator logged [1,723 events](controls.jsonl).
These cover one setup statement, 912 events for fixture setup and
verification, 540 successful plans and 270 authorized reads. Every
returned value equalled both independent references. There were no
plan or read failures. Median time for the two plans and read was
177.18 ms, with a nearest-rank p95 of 383.66 ms. This excludes fixture
setup, language processing and any inference. Hosted cost was EUR 0.
The coordinator stopped. Final replay rebuilt every query from the
original English after the last review fixes.

## Transfer to other wording

We froze the planner source hashes and [threshold](language-registration.json)
before collecting new wording. After registration the offline audit
reader split its type guard for static checking. The diagnostic verifies
the original spelling and all planner sources against their frozen hashes. Three separate authors each
received business facts and intent descriptions without the original
questions, planner, rows or expected values. For each of the three
releases they supplied two independent phrasings of each of the first
three semantic calculations and one missing-fact question. The tasks
reuse known meanings. This is a more limited test than a new blind
trial. Keep [all 21 requests](language-questions.json) for development
and exclude them from future blind samples.

All prompts could be built. Four numerical phrasings contained unsupported punctuation, including
quoted markers and a range written with a dash. Fourteen others still failed
to produce a complete plan. All three missing-fact questions had no
plan. We did not test a model refusal and no such credit is available.
No query or inference ran for this diagnostic. The predeclared minimum
of six admitted calculations with at least one per domain, no wrong
values and no missing-fact proposals failed at the first step.

From packages/engine, run
`python -m pytest -q tests/test_relation_controls.py` to recheck the
audit trail and language diagnostic offline. Historic scores, thresholds
and all five T-001 criteria still apply. The model cannot approve a
plan it never sees. Next, test a way for the model to express a typed
calculation directly when the exact wording is unfamiliar. Keep the
authorization path, count every attempt on absent facts and test
new language before another five-way study.
