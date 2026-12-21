# Confirming an explicit business query

21 December 2026 in Paris. This optional Wave 0 check lets a person
review the requested calculation before either [compiler](../query-targets/README.md)
receives it. It makes no model call. Ordinary Ask is unchanged.

## What the person reviews

> Show total net sales in cents by region and shop where shop is A or C and region is EAST from 2024-02-29 to 2024-03-01 top 3.

The request needs one approved metric. It can start with `Show` and
end in a period or question mark. The remaining clauses are optional
and follow the order shown above.

* `by` names grouping keys in order, joined with `and`.
* `where` joins conditions with `and`. Use `is` and one or more
  member codes separated by `or` for each condition.
* `from` and `to` include both ISO dates. The source must have one
  unambiguous date field available to the caller.
* `top` requires grouping. The planner ranks the measure in descending
  order, then the group keys in ascending order to break ties.

The entire request must fit in 2,000 ASCII characters. Labels and
keywords ignore case. Codes are case-sensitive. Unsupported words,
unknown labels and partially specified restrictions require clarification.

## Checks before compilation

The [wording](../../../../packages/engine/ontaix_engine/analytics/explicit_query.py)
comes from the approved tenant, source and release. Only permitted
labels and member codes participate. A hidden code and an unknown
code produce the same error even when a later clause is malformed.

`phrase` renders only the requested choices. It omits implicit access
restrictions, physical names and caller details, then parses the text
again to check that every choice survived. Showing this text alone
cannot establish that a proposed interpretation matches a person's
original question. The person must review it and confirm or correct it.

`QueryPlanner.explicit` can resolve the full request directly. When
checking a draft, supply it as `proposal`. A missing value supplied as
`None`, a changed grouping, a different measure or any added or lost
restriction fails. Order within a set of member codes is immaterial.
Both compilers still enforce the live grant and the target's capabilities.
An explicit phrase confers no permission to read. Recheck the grant and
audit the read through the data plane at execution.

## Results and limitations

An independent author received the grammar and wrote [28 cases](questions.json)
with expected selections or refusals. The [study](../../../../packages/engine/trial/explicit_study.py)
checks the same requests on both targets. All 16 supported requests
matched and all 12 unsupported requests were refused. On 32 synthetic
populations, all 512 DuckDB reads matched an independent Python
calculation. External database access was disabled. The 16 DAX
statements and XMLA parameters were checked offline. **Zero live
Power BI queries ran.** There was no hosted model spend.

The [dense replay](../../../../packages/engine/trial/explicit_scale.py)
loaded one million new synthetic rows in each of two fresh in-memory
databases. The second load reversed the input order. Each load included
200,000 excluded rows worth a trillion cents each, null entries, zero
units, negative sales and 97 dates including leap day. All 32 reads
matched a streaming Python calculation on the requested operations.
Both orders had [the same trace](scale.json). This checks correctness
on a larger population with the same 16 requests. DuckDB used one
thread and a configured memory limit of 256 MB.

The [pairing test](../../../../packages/engine/tests/test_explicit_study.py)
crosses all 28 questions with all 16 valid selections on each target.
Each target accepted the 16 intended pairs, rejected all 240 incorrect
substitutions on supported requests and refused all 192 combinations
involving unsupported requests. These are repeated checks on the same
questions and add no new independent examples.

A separate [concurrency test](../../../../packages/engine/tests/test_explicit_query.py)
ran 960 plans for 320 synthetic tenants across three catalog revisions,
alternating targets. Eight threads shared a 256-entry template cache.
All plans retained their own row restriction, rejected mismatched
tenant and revision labels and kept implicit filters out of the
confirmation. This tests isolation within one worker. It gives no
throughput estimate for a distributed deployment.

The [results](results.json) also record an important limitation. The
check vetoed every one of the 11 bad proposals in the earlier
[24-question study](../typed-schema/README.md). It could verify
**zero of the 18 answerable free-form questions** even when supplied
with their correct selections. The narrow grammar explains why the
bad drafts failed. Keep this as an optional confirmation format.
These checks measure conformance and add no blind accuracy score.

## Reproduction

Run from `packages/engine`. Only the database replay needs the
optional DuckDB 2.0.1 package. It compares the new results and trace
digest with the saved evidence.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_explicit_query.py tests/test_explicit_study.py
.venv/Scripts/python -B -m trial.explicit_study
.venv/Scripts/python -B -m trial.explicit_scale
```
