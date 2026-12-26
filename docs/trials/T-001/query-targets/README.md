# One business selection across query languages

21 December 2026 in Paris. This opt-in Wave 0 implementation adds
a proposal and compilation path. No production query route changed.

A user can ask for net sales by region. The [logical contract](../../../../packages/engine/ontaix_engine/analytics/business_query.py)
can represent that request without a database identifier or query text.

```json
{"metric":"net","group_by":["region"]}
```

The authenticated data plane supplies the tenant, caller, read grant,
approved catalog revision and connection. A model sees the question
and permitted logical names only. It can propose one selection. Unknown
keys, formulas, extra fields, stale grants and unavailable operations fail
closed. Ambiguity can produce an empty object, which requires clarification.

The [planner and compilers](../../../../packages/engine/ontaix_engine/analytics/query_targets.py)
turn that selection into the SQL operation on the approved column or
a reference to the existing Power BI measure `[Net Sales]`. SQL
and DAX have different parameter and null semantics. They should never
translate each other's output. Both use the same validated selection.

## Supported contract

* One exact whole-number sum or count of nonblank values, with
  up to four group keys. Exclude groups with no contributing value.
  An empty total has one null or blank result. Zero remains zero.
* Canonical member keys, inclusive ISO date ranges from 1901 and
  optional top N by descending measure, then ascending group keys.
  Dates must be date-only and group keys non-null with equivalent
  sorting, case and uniqueness on both systems. Sums must fit both
  targets. The release needs tests for these invariants.
* Trusted grants supply mandatory row restrictions. Filters can narrow
  a grant. Independent membership sets cannot represent correlated
  pairs. Enforce those with a pre-scoped source or native row security.
  Never expand pairs into independent lists. Reject incompatible scopes.
* Before a DAX proposal, require a read-only delegated identity and a
  verified model binding. The release must prove the measure respects
  filtering and the user's row security. In particular a measure may
  remove an application filter. The declared flags and matching catalog
  signatures do not prove live equivalence.
* [DAX query parameters](https://learn.microsoft.com/en-us/dax/dax-queries#parameters-in-dax-queries)
  are text. The adapter emits a parameterized
  [XMLA Execute element](https://learn.microsoft.com/en-us/analysis-services/xmla/xml-elements-methods-execute)
  for an already scoped catalog session. Date components are extracted
  explicitly. Grouped requests use [SUMMARIZECOLUMNS](https://learn.microsoft.com/en-us/dax/summarizecolumns-function-dax).
  The [Power BI Execute Queries REST API](https://learn.microsoft.com/en-us/rest/api/power-bi/datasets/execute-queries)
  has a different request schema. No DAX text substitution is supported.

## Extending and scaling the planner

Register a trusted target at worker startup. Its capability declaration,
access checks, statement renderer and parameter binder are separate.
Require a new conformance suite for each target, including an explicit
refusal for every unsupported operation. The third test implementation
demonstrates dispatch only. It adds no language support.

A process shares one [capacity limiter](../../../../packages/engine/ontaix_engine/analytics/query_capacity.py)
across targets and tenants. Admission holds a slot until the read
finishes, including exceptional exits. A busy tenant fails immediately.
The planner caches up to 256 **statement templates** per instance.
The cache key includes tenant, release and physical shape. Every call
checks the current grant and binds fresh arguments. It stores no model
prompts, query results, parameter values or caller identities.
Admission emits a required audit event before yielding and records
success or failure afterwards. It can report denials and saturation.

Live integration still requires a trusted data-plane adapter, durable
audit sink, delegated identity verification, shared quotas across worker
processes, source-specific timeouts, row and byte caps and cancellation.
Never use a prepared object as an authorization token. Recheck the
live grant at execution. Do not retry on a different target automatically.
The tests establish process-level admission behavior only.

## Evidence and limits

The [synthetic control grid](../../../../packages/engine/trial/query_target_study.py)
contains 60 selections and two row grants. A Python calculation supplies
expected totals and groups for every population. Tests include leap days,
empty and sparse data, null amounts, ties, negative values, excluded
high-value rows and insertion order changes.

[DuckDB 2.0.1](duckdb.json) ran 120 prepared SQL cases on each of 32
populations twice in fresh databases, reversing insertion order. All
7,680 checks and 10,578 result rows matched. A second full run reproduced
the trace digest. DuckDB used a single thread with external access off.

The 120 selection and grant combinations reduced to 80 distinct statements
per target because some user filters already imposed the row restriction.
All 120 DAX cases and XMLA parameter maps were
checked offline, including statement and parameter round trips. **Live
DAX executions were zero.** Neither Power BI Desktop nor a report was
opened. Before enabling the connector, test on an approved synthetic
semantic model with independent totals, both roles, denied rows, blank
results and a filter-removing measure that must fail release validation.
A live service must also verify the XMLA session, model and delegated user.
No Power BI accuracy or performance claim follows.

[Trino 484](trino.json) executed the same 120 cases on
three synthetic populations using [EXECUTE IMMEDIATE](https://trino.io/docs/current/sql/execute-immediate.html)
and typed bound values. All 360 reads matched the reference. The
[audit](trino.jsonl) records 1,088 unique events including both plan
checks per statement. Median answer read time was 105.21 ms and
p95 was 192.91 ms. These timings exclude planning and the language
model and were measured on a shared development machine.

The initial attempt and a diagnostic repeat both stopped at the first
validation. Trino reported INVALID_PARAMETER_USAGE on a prepared
EXPLAIN. Validating the whole prepared command keeps its arguments.
The replay also needed to recognize the space after the comma in
Trino's DECIMAL(38, 0) metadata. Both failures have regression tests.
The original typed values were preserved. All isolated coordinators
were stopped. Only generated rows and local software were used.
No provider cost or fresh language accuracy score arose here.

## Reproduction

Run from packages/engine. The live DuckDB check requires its optional
MIT-licensed Python package in the development environment. The
archive test has no database dependency.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_business_query.py tests/test_query_capacity.py tests/test_query_target_study.py tests/test_query_target_trino.py tests/test_xmla_parameters.py
.venv/Scripts/python -B -m trial.query_target_study
```
