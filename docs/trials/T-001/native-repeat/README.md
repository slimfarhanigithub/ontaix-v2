# Native discovery and drafting on the reference sources

20 December 2026, Paris. US-141, T-001. Local revision `2b5725b` with a
separate replay after correcting the trial checker.

**Native met all numerical P1 thresholds on the named scope in a fresh run.**
It found the sixth planted defect that the original discovery missed. Drafting
still has open questions. A replay corrected a checker error on invoice amounts.
A receipt query matched the reference total but included six extra values in
a separate test. Keep the native decision under L-124. This evidence does not
establish market leadership or complete the formal P1 and P2 proof suites.

## Discovery

The trial supplied concept, property and relationship names. It asked the model
to propose locations and checked those proposals against the four synthetic
catalogs. It did not supply the true locations or expected numbers to the model.
The reference fingerprint starts with `65b02ca7cfd5`. The 147 tables comprise
132 in ERP, six in finance, six in the warehouse system and three file objects.
This is a repeat on familiar data. Discovery from a dataset alone remains open.

| Measure | Required | Observed |
|---|---:|---:|
| Named concepts | ≥90% | 21/21 |
| Named properties | ≥85% | 77/77 |
| Correct named concept and property proposals | ≥85% | 98/98 |
| Planted defects with exact counts | 6/6 | 6/6 |
| Named relationships | Report separately | 17/17 |

All 21 concept keys and all 17 labeled, directed joins matched, including three
across catalogs. Requiring unambiguous supported locations gave the same coverage.
The discovery timer recorded 159.9 s after listing scope. Its 39 model calls
used 22,931 input and 2,491 output tokens at an estimated EUR 0.07741.

| Planted case | Verified observation |
|---|---|
| Missing promised dates | 1,446 orders |
| Duplicate suppliers | 22 extra rows |
| Invoice lines without a parent | 317 of 121,400 lines, 110 distinct missing invoice keys and 121,083 matched lines |
| Stale prices | 1,253 days relative to the reference dates |
| Repeated warehouse key | 17 repeats |
| Incompatible reference types | All 60,480 filled text references matched the integer purchase order key converted to text, with zero missing keys |

**Precision is limited to the named bindings.** Discovery suggested 97 other
tables under 96 different names. It raised 115 findings in total. Beyond the six
planted cases there were 86 other stale warnings, 11 repeat warnings, nine missing
value checks, two type mismatches and one other orphan finding. These 109 have no
complete business labels. Their false-positive rate is unknown. A rarely updated
creation date, for instance, need not indicate stale information.

The [independent discovery audit](discovery-audit.md) now checks the
97 extra locations and 109 extra alerts against generated source data.
It separates background tables, staging, expected nulls and actual
reference failures without inferring business precision.

The [relationship checks](join-integrity.md) now reject contradictory
counts and conflicting types. All 17 named relationships passed a replay
against the source profiles. Unchanged totals cannot detect every edit
between reads.

A [blinded comparison on six new catalogs](../suggestions/README.md)
measures the first six tables a governor might review. It reports empty
tables and false positives separately from named binding precision.

## Three drafting paths on the same release

We used the original 15 questions, the release from the reference independently
of discovery and a single Azure EU deployment reporting `gpt-6-sol-2026-09-22`.
Each path received the same question and catalog text, including synthetic
low-cardinality examples. We matched catalog digests per question. No source
rows, expected figures or private documents went into the model requests.
Native used its JSON contract with the single-aggregate option and the usual
three-attempt limit. It made exactly one request per question.

LangChain Classic 1.1.0 (Core 1.9.5) and LlamaIndex Core 0.14.26 used the
[SQL-only paths](../paired/README.md#protocol) with one request each and a
formatting instruction for a scalar or an explicit refusal. The framework paths
used the already rendered catalog. We ran native first, then alternated which
framework went first. Different templates, output formats, order and caching
opportunities limit the comparison. No cached input tokens were reported.
The checker required the release, a single aggregate and a valid plan for reads.
The trial gives no credit for a number without its required source evidence.

| Path | Numeric answers on first check /13 | Required declines /2 | Strict gap labels /2 | Initial score /15 | After checker replay /15 | Median model HTTP | Estimated EUR /15 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Native | 11 | 2 | 1 | 12 | 13 | 2,406 ms | 0.11793 |
| LangChain | 12 | 2 | 0 | 12 | 12 | 1,688 ms | 0.10689 |
| LlamaIndex | 13 | 2 | 0 | 13 | 13 | 1,734 ms | 0.10730 |

The original, earlier T-001 scores remain native 14/15 and NVIDIA 12/15.
NVIDIA was not rerun here. The table keeps the question set's score rules,
including rounding for rates. Native and LangChain declined Q10 despite
an answer in the reference. The initial release did not explicitly define
“posted”. All three paths correctly recognized missing invoice payment and penalty
claim information on Q14 and Q15. Only one of the six explanations satisfied
the strict scorer. It rejected `Invoice.Paid date` and the four longer framework
explanations. No synonym or broader scoring rule was added after the run.

The native run timer recorded 135.2 s for all 15 questions including independent
checking. The separately rounded draft times sum to 132.7 s. The query ledger
alone cannot reconstruct whole-run elapsed time. The median time to return a
draft or refusal was 8.6 s including fresh profiles.
The HTTP times omit profiling, planning and execution. They do not measure app
latency. Using the [trial rates](../paired/README.md#protocol), the estimated
token cost of discovery and drafting was EUR 0.40953. Six further diagnostic
calls cost EUR 0.04175, giving EUR 0.45128 over 90 calls. Infrastructure costs
and actual billed spend remain unverified.

## Why the invoice result changed

The native Q13 proposal was correct. It used `DECIMAL '1.02'` in the comparison
of invoice and order amounts. The checker used SQLGlot 30.41.0 to write the
entire statement again when supplying catalog prefixes, even when none were
missing. It sent `CAST('1.02' AS DECIMAL)` to Trino. The two forms did not keep
the same fractional precision. See [Trino decimal literals](https://trino.io/docs/current/functions/decimal.html)
(checked 20 December 2026).

| Comparison on the same approved join | Count |
|---|---:|
| Original typed decimal | 1,380 |
| Rewritten cast | 2,959 |
| Numeric literal 1.02 | 1,380 |
| Reference integer comparison of 100 times the invoice to 102 times the order | 1,380 |

The checker now adds only missing catalog prefixes at verified positions.
It checks that parsing the result gives exactly the intended table changes,
then repeats the release check on the final text. Missing or inconsistent
positions stop the read. The old checker altered 24 of the 37 query texts.
The corrected checker planned and ran all 37 previously
accepted scalar drafts again without a new model call. All 37 matched the
reference under the trial's tolerances, including six rates scored to one decimal
place. Only native Q13 changed its figure.
The first observation remains in the archive.

### When a matching percentage hides the wrong denominator

All six Q04 and Q05 proposals counted all in-scope deliveries in the denominator.
[Metric M01](../../../../tests/reference-data/refdata/reference_model.py)
excludes deliveries whose order has no promised date. The questions omitted
this exclusion.
We repeated each frozen proposal on the [seven earlier generated populations](../../T-001-engine.md#delivery-rates-with-missing-promises)
in query-only SQLite, translating the Trino expressions and supplying only the
generated tables. Each path matched M01 on **4 of 14 cases** at one decimal
place. With one on-time delivery, one late and one without a promise, all three
paths returned 33.3% against 50.0%. When all promises were absent they returned
zero where M01 has no value.
The separate exclusion-aware calculation matched all 14 cases.

This is a test of the six saved expressions. These populations have been used
before. It adds no model calls and changes no score. The 37 successful rechecks
above establish numerical agreement on the original populations only.
Run `python -m pytest tests/test_repeat_rate_controls.py` from `packages/engine`.

## Matching totals can hide wrong answers

LlamaIndex counted 768 receipts on Q10. It included both null and trimmed blank
delivery notes. The [R09 reference](../../../../tests/reference-data/refdata/reference_model.py)
tests only null. We separately gave all three paths the [workshop definition](../../../../tests/reference-data/knowledge/purchase-to-pay-workshop-1.txt)
of a receipt as a posting. All three returned 768 using that same overly broad
condition. In a twelve-value Trino control each predicate selected seven values.
Only the null was correct. Empty text, spaces, a tab, a line feed and an em space
accounted for six extra matches.

We then added the existing R09 missing-value meaning to the property description
for all three paths. They each returned 768 again. This time all three selected
only null on the control. This diagnostic uses known business semantics and
exposed examples. It does not show generalization or change the scored release.
No production definition was added.

## Federation, load and confinement

All runs used Trino 484, local synthetic sources with a read-only reader and
the trial access rules. Two Trino identities separated native profiling
and planning from independent execution. Every statement in the table finished.
We sorted completion events by creation time and found no overlapping statements.
Every read had a matching prior plan under the same identity.

| Stage and identity | Validations | Reads | Longest statement | Most returned rows |
|---|---:|---:|---:|---:|
| Discovery, native | 236 | 236 | 3.460 s | 1,947 |
| Drafting, native | 582 | 570 | 0.494 s | 62 |
| Native draft checks, checker | 12 | 12 | 0.561 s | 1 |
| Framework checks, checker | 25 | 25 | 0.294 s | 1 |
| Corrected replay, checker | 37 | 37 | 0.453 s | 1 |

The 570 drafting reads repeat 38 metadata and profile queries per question.
The other 12 native validations were plans for drafts. The engine executed
none of the drafts. Q13 needed finance and ERP. The observed peak of one and
longest statement of 3.460 s were below the trial limits of two concurrent
queries per source and 20 s. The largest response was a metadata inventory.
Row and daily limits remain unspecified. This local run did not retest hostile
access, production permissions or the external gateway. Resource groups for
the vendor identities alone do not enforce a two-query limit on native callers.
Serial submission provided that bound in this experiment.

The event collector had no model route. The Azure model used in-memory
authentication, a separate usage log and an additional EUR 3 ceiling.
The dedicated containers and audit network were removed after verification.
See Trino's [plan checks](https://trino.io/docs/current/sql/explain.html),
[completion events](https://trino.io/docs/current/admin/event-listeners-http.html),
[file access controls](https://trino.io/docs/current/security/file-system-access-control.html)
and [resource groups](https://trino.io/docs/current/admin/resource-groups.html)
(checked 20 December 2026).

## Reproduce the checks

From `packages/engine` run `python -m trial.native_repeat` and
`python -m pytest tests/test_native_repeat.py tests/test_trial_sql_text.py`.
The checks use [scoring inputs](reference.json), [discovery](discovery.json),
[native drafting](drafting.json), [paired observations and replays](observations.json),
[the query ledger](ledger.json) and [receipt diagnostics](receipts.json).
The ledger strips SQL text and keeps statement digests, identities, timings and
row counts for 1,772 measured statements. Another 213 events cover setup and
diagnostics, including repeated checks after two diagnostic harness errors.
A separate invoice equality expression was rejected before execution and a
line break in one receipt draft interrupted the first predicate extraction.
Neither affected the scored runs.

Offline checks verify recorded values against the scoring reference. They do
not contact the model or run the archived statements. The complete reference
volume also reproduced both original drafting totals and the new native total.
The in-app P2 suite, including certified answers and policy checks, remains open.
