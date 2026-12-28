# ontaix-engine

The adapter to the discovery and query engine (architecture section 7). The API depends on the `Engine` protocol of `ontaix_engine.engine`, never on a vendor's API.

| Operation | Returns |
|---|---|
| `discover(scope)` | candidates for bindings, joins and new concepts |
| `draft_query(question, catalog)` | SQL text, the elements it used, a confidence; or a refusal |
| `check_answerable(question, catalog)` | answerable, or the missing elements |
| `snapshot()` / `restore(snapshot)` | the engine's model, for pinning in a release |
| `health()` | availability |

### Opt-in event analytics trial

Import `ask` from `ontaix_engine.analytics.routing`. Call
`ask(question, release, organization, approved, complete, guided=True)`
to try the follow-up instructions. Omitting `guided` uses the original
trial instructions. Both leave the engine factory and app defaults unchanged.

- The caller supplies a trusted, authorized `EventRelease` for one
  `catalog.schema.table`. Order its nine fields as unique event ID,
  parent ID, day, status, units, cents, note, area and verified boolean.
  Map each status to a single uppercase letter. Scope applies before
  aggregation. Rates with an empty denominator produce SQL NULL.
- Supply only authorized, versioned `ApprovedMetric` entries. An exact
  normalized alias for the organization, table, revision and scope uses
  the certified selection without a model call. Multiple matches return
  `ambiguous`. No match sends one request to `complete`, which accepts
  a request dictionary and returns the approved EU model's JSON text.
  Missing facts, invalid proposals and transport failures have separate
  outcomes. The planner never takes SQL from the model.
- A `certified` or `compiled` decision carries a `query` with Trino SQL,
  positional `?` placeholders, a parameter tuple, an explanation and a
  fingerprint. The caller must enforce data-plane authorization, validation
  and planning before execution. This trial entry point never executes SQL.

`trial.semantic_search` separately tests exact aliases, PostgreSQL text
search and pgvector ranking on a caller-authorized projection. Search
results cannot approve a metric. Neither search nor certified reuse was
credited in the [accuracy comparison](../../docs/trials/T-001/typed-analytics/README.md).

### Opt-in calculations with multiple steps

`ontaix_engine.analytics.calculation_planner.propose(question, release, complete)`
accepts an authorized event release and uses a single model call. The
`compiled` route carries a prepared proposal. The other routes are
`missing`, `unsupported`, `invalid` and `unavailable`. Use the first two
to distinguish an absent fact from an operation the language cannot express.
The explanation and any missing-fact text are for review. They do not prove
that a proposal captured every requested condition.

For the guided trial, `ontaix_engine.analytics.guided_events.propose`
takes the same arguments. It adds explicit type and step instructions
on the first attempt, with at most one fixed hint for an eligible failed
calculation. It has no database access. A valid plan can still choose
the wrong ordering or grouping. The [matched comparison](../../docs/trials/T-001/guided-events/README.md)
keeps such errors in the score and leaves the application unchanged.

For one authorized parent and detail relationship, use
`ontaix_engine.analytics.related_planner.propose` with a trusted
`RelatedRelease`. Check the scoped views and key integrity first. At
parent grain the compiler summarizes matching details before joining,
keeping childless parents. At detail grain it omits the parent amount.
The [development study](../../docs/trials/T-001/related-controls/README.md)
describes the supported roles, safety limits and replay.

The separate `ontaix_engine.analytics.ordered_events.propose` adds guidance
for ranking by a field and identifying consecutive calendar days. Include
a deterministic tie order for `row_by`. Use `day_run` only as a key together
with its partition fields. The [regression controls](../../docs/trials/T-001/ordered-controls/README.md)
measure hand-written calculations. The new drafting guidance is opt-in.
The shared compiler accepts both new operations.

The separate `ontaix_engine.analytics.feedback.propose_with_feedback`
takes the same arguments. Budget and authorize each callback, up to two.
A rejected calculation may receive one fresh proposal with a fixed stage
hint. Earlier model text and query results never enter the second request.
A refusal, provider failure, unknown step or explicitly out-of-scope
location constructor ends the attempt. A compiled proposal still requires
normal review, policy checks and planning. See the [development check](../../docs/trials/T-001/calculation-feedback/README.md).

Use `["exact", "note", ""]` for exactly empty text. This comparison
returns false for a missing note. Use `["null", "note"]` for absence.
Comparisons preserve spaces, punctuation and case.

For an already structured calculation use the compiler directly.

```python
from ontaix_engine.analytics.calculation import compile_calculation

plan = {
    "steps": [["filter", ["and", "flag", ["eq", "cents", 0]]]],
    "result": ["distinct", "entity"],
}
prepared = compile_calculation(plan, release)
```

This example counts distinct parents of verified events with exactly zero
cost. The compiler applies the permitted areas before any step. It accepts
up to six steps, ten named intermediate values and eight bindings per step.
Window orders and offsets are validated structural choices. Filter values
use positional parameters. Keep the approved release and source identity
bound to the query. The data plane must check access, validation, execution
limits and plans. These experimental functions never execute a query.
See the [development diagnostic](../../docs/trials/T-001/composable-plans/README.md).

### Optional calculation review

For an already authorized event or related release, call
`ontaix_engine.analytics.review_planner.propose(question, release, complete)`.
The caller budgets at most two callbacks in total and independently checks
the scope and source. An accepted draft must compile and pass a check for
omitted conditions. The check can reject a draft or miss a semantic error.
Treat refusal text as untrusted. Never skip access, query or plan validation
based on this result. See the [regression results](../../docs/trials/T-001/coverage-controls/README.md).

### Scoped native scalar drafting

`ontaix_engine.analytics.scoped_draft.draft_scalar(question, release, model, source)`
accepts an authorized EventRelease or RelatedRelease. The source must
already expose exactly the approved views, with scoped rows, matching
metadata and validated keys. The function can refuse a named location
before contacting the model. Otherwise it drafts at most once, without
profiles, and asks the source to plan a checked scalar. It never executes
the query. The caller still enforces the full data-plane policy.

For a compatible deployment, the optional OpenAICompatibleChatModel
keyword `reasoning_effort` accepts `"low"` or `"none"`. Omitting it
leaves the wire request unchanged. Meter each request and set the
completion ceiling explicitly. The [stress report](../../docs/trials/T-001/scoped-drafting/README.md)
explains the English phrase and SQL literal checks and their limitations.

### Whole-number and window drafting

For an explicitly requested whole number, opt in with
`ontaix_engine.analytics.precise_draft.draft_integer(question, release, model, source)`.
It uses the same scoped source and single metered request as draft_scalar.
Use a release whose row visibility, including geography, is already
enforced. Require the exact authorized views, verified types and keys.
This function cannot authorize or execute its own proposal.

The optional compiler handles certain outer whole percentages and
basis points. Other SQL may pass through unchanged. A single event
release also allows one constrained window program over every observed
date. The shared provider checks now reject competing window drafts.
After the data plane independently checks and executes accepted SQL,
call `integer_cell(rows)` on the typed driver rows. Reject the result
on ValueError. Never treat a missing value as zero by default.
See [scope and regression evidence](../../docs/trials/T-001/precise-integers/README.md).

### Event programs

The opt-in `analytics.program_planner.propose` can compile conditional
event anchors, grouped navigation, parent selection and bounded shared-day
pair counts. Pass an authorized release and meter each callback. Enforce
the read policy and validate pair counts with `analytics.event_program.pair_value`.
A null result requires abstention. See [limits and known-question checks](../../docs/trials/T-001/event-programs/README.md).

### Selected implementation

[ADR 0008](../../docs/adr/0008-engine-adapter-and-trial.md) selects the
native implementation for discovery, drafting and answerability. Call
`ontaix_engine.create_engine(model, source)` with a scoped metadata source
and the approved model. Each call creates an independent native instance.
Both the factory and direct construction of `NativeEngine` require an
integer attempt limit from one to four. By default, each `draft_query`
makes up to three model calls including the first draft (FR-ASK-02).
A rejected draft consumes one attempt whether it fails the release
check or the plan check. Exhaustion returns `DraftRefused` with
`failed=True` and no missing items. A valid catalog refusal stops
immediately with `failed=False` and names the missing items. A model
failure ends the request without switching to another engine.

The T-001 runner uses `single_aggregate=True` for questions that request one
count, amount or rate. This checks the outer expression before planning. It does
not infer the expected shape from question text. Leave it off for ordinary
tabular requests. The caller must still check the number and type of returned cells.
See the [comparison and limits](../../docs/trials/T-001/paired/README.md#one-aggregate-per-question).

The NVIDIA adapter is available for explicit trials. API integration and
tenant isolation remain separate delivery work. The original measurements
and limits of the choice are in [T-001](../../docs/trials/T-001-engine.md).

### Implementations

- `ontaix_engine.nvidia.nvidia_engine.NvidiaEngine`: NVIDIA Auto Ontology (Apache-2.0) through its REST API, one instance per organization on the private network of the data plane.
- `ontaix_engine.native.native_engine.NativeEngine`: metadata and profiles from a `MetadataSource`, mapping and drafting by a language model given the catalog, every draft checked by `ontaix_engine.validation.resolve_drafted_sql` (sqlglot).

`trial/` holds the setup and the measurement scripts of trial T-001; the report is `docs/trials/T-001-engine.md`.

### Reading scoped metadata

The Trino trial adapter requests the exact schema and table pairs selected
for each source. It checks returned names again before building the catalog.
SQL identifiers and text literals have separate quoting rules.

The optional value query groups on the original typed column. A column with
one to twelve distinct values may supply examples. A change to the filled or
distinct count withholds its group. The adapter checks the group size, unique
labels and frequencies before using it. Ties use ascending text order.
Replacing values while preserving both counts can still change the examples.
The two statements do not share a snapshot. Hybrid replay keeps examples off.

Run `uv run pytest -q tests/test_metadata_scope.py tests/test_profile_scope.py`
for schema and table filtering, quoted names and count changes.

### Discovery inventory

Both adapters first check for ambiguous table names, repeated concept or
relationship labels, and missing relationship endpoints. Property labels
must be unique within a concept and can repeat across concepts.
The trial checks the request before a separate NVIDIA compilation or
export. NVIDIA still compiles its configured connections, so access rules
at the sources remain necessary.

Native discovery requires exactly one current metadata entry per requested
table. It verifies column names, types and declared keys before profiling.
Every profile must cover exactly those columns with matching types and
plausible counts. The trial checks raw Trino counts before asking for
examples. Labels are optional and can include empty strings. Date evidence
must be a complete value on a populated date or timestamp field.

An inconsistent inventory stops discovery before model prompts, join checks
or findings. Drafting can proceed without optional examples. The local
comparison checks all profiles, including unbound tables, before reusing
or submitting a join check.

Run `uv run pytest -q tests/test_discovery_inventory.py tests/test_profile_scope.py`
for request validation, profile consistency and connector regressions.

### Discovery response checks

A failed ranked hit cannot select a parent or hide a later clean hit.
An entirely failed retrieval raises an availability error. Native discovery
checks each requested label separately. A usable proposal or an explicit null
can replace a failed row for the same label. An unrelated success cannot.
An empty list is distinct from an absent or malformed list. Optional table
echoes must name the same fully qualified table, ignoring case. Concept,
property and column labels remain exact. Discovery keeps only text reasons.
Both adapters skip work on a valid empty table scope. NVIDIA also avoids
retrieval if no exported term qualifies for the selected tables.

Run `uv run pytest -q tests/test_discovery_responses.py` to check both adapters.

### Supported locations in discovery scores

`score(result, reference)["supported"]` reports a separate fraction for each
kind of location. Each concept and field needs a single exact location.
A field needs its own correct parent. Each physical join needs both parents
and an exact positive confirmation without a contradictory one in either
direction. A variant spelling can contest a match but cannot establish it.
A provider's confirmation alone does not establish a business relationship.
Run `uv run pytest -q tests/test_discovery_support.py` for the offline cases.

### Storage requirements for disputed properties

The optional T-001 selector `trial.property_evidence.resolve_with_evidence`
accepts exact scoped metadata and a mapping from a concept and property pair
to `numeric`, `temporal`, `text` or `boolean`. Provide requirements separately
from the answer sheet. An unknown type on a competing field leaves the
typed property for review. A matching type cannot prove business meaning.

The default `veto` policy can only withhold a location from `hybrid.resolve`.
The two experimental policies can also introduce a new choice. `typed`
eliminates incompatible proposals before resolving competing claims.
`corroborated` also requires a unique whole-word name match across the table
for a newly selected field. Both introduced wrong choices on independent data.
These experiments leave the original selector and engine decision unchanged.

Run `uv run python -m tests.test_property_evidence` offline for all 605
cold-chain pairs. For the frozen proposals, run
`uv run --extra trial python -m trial.check_property_evidence --port 18081`
on the local T-001 stack. Use `--truth-stdin` to supply the matching
synthetic reference instead of the default file. The report lists metadata
reads and validation statements separately. It prints results without
writing a report or requesting a new provider answer.

### Competing concept proposals

Native discovery keeps distinct proposals for review. A concept pointing
to multiple tables cannot supply a parent for a property or a named
relationship. If only the proposed key differs, table-level work can
continue. A declared key takes priority. Otherwise discovery uses an
inferred key only when all proposals from unambiguous parents on that
table agree. A missing key counts as disagreement with a supplied key.

Field checks run once per physical table, even when several concepts
refer to it. Direct verification uses the same rules. The full hybrid
selector still requires unambiguous input labels. Run
`uv run pytest -q tests/test_discovery_parents.py` for conflicting,
reordered, repeated and failed proposals.

### Current examples for draft questions

A data plane may implement `DraftProfiler` to return only fields that supply
examples. Other readers still use `profile`. Discovery always uses complete
profiles. Neither path reuses evidence across questions.

For two to eight selected fields on a `fin` or `wms` table, the T-001
drafting reader first requests counts on up to 64 rows. Seeing thirteen
distinct non-null values rules out a field. No values from this step go
into the prompt. Any other field, including one with only nulls in the
subset, still needs a grouping query over the full table. A single
selected field goes straight to grouping.

Each branch groups typed values before formatting and allows for a null
group and a thirteenth non-null group. The reader verifies totals and
frequencies against the earlier counts. If the two observations conflict
it withholds the examples. The two reads do not share a snapshot. A change
that preserves the observed counts can escape detection.

The extra count can increase the statement count. On the measured inputs
it reduced CPU time at both database containers and the data they sent.
Other trial catalogs and wider selections keep ordinary profiles. See the
[paired results](../../docs/trials/T-001-engine.md#database-work-for-draft-examples)
for the scope of the comparison.

Run `uv run --extra trial python -m trial.check_draft_profiles --port 18081`
against a local trial Trino to compare twelve generated relations with direct
Python counts. The check creates no tables and contacts no model.

## Type warnings on named relationships

A relationship check reports a type mismatch when at least one key
matches and the two declared types belong to different families.
`FLOAT` belongs to the numeric family alongside `REAL` and
`DOUBLE PRECISION`. `BOOL` and `BOOLEAN` belong to one logical family.
This classification is for reporting only. A reader still has to
supply acceptable types consistent with the metadata for each
endpoint. No cast, relationship or SQL is approved by a family match.

The [PostgreSQL type table](https://www.postgresql.org/docs/current/datatype.html)
lists the Boolean and floating-point aliases. [SQLite's affinity rules](https://www.sqlite.org/datatype3.html)
group the three floating-point declarations under REAL. Sources checked
on 20 December 2026. This is a distinction between broad categories.
Widths, rounding and value equality still matter for actual joins.

In `tests/test_join_type_families.py` SQLite preserved the declared
names across 27 type pairs and three synthetic populations per pair.
The original warning logic raised six false alarms per population.
All 18 are now absent. The 30 expected cross-family warnings remain.
Python membership checks agreed with the aggregate counts over
212,814 reference rows including nulls. This is a local regression
on selected declarations. The 18 archived relationships retain their
original family classifications. The separate optional probe below
still only considers text references to integer keys.

## Checking references outside named relationships

Native discovery refreshes the profiles for the selected tables on every run. After
checking the named joins, it looks for text columns ending in `_ref` or `_reference` with
one corresponding integer `_id` key of the same stem in another table of that source.
A declared key takes precedence. Otherwise a requested concept must supply a complete,
valid key. The target must have one filled, distinct key per row. The additional check
uses simple identifiers only and skips references already used in a named join.

In table and column order, the engine asks the data plane for up to eight extra join
profiles. The trial's Trino adapter asks for both key types and the three counts in
one aggregate per profile, so the limit is eight additional statements. It groups by the
converted target key to avoid counting the same match twice. The join aggregate returns
only counts and key types. The log gives the number of eligible checks omitted if the
limit is reached. The engine reports a type mismatch only if every
non-null value matches after conversion to text and the aggregate agrees with the
reference count. The finding adds no relationship. The check cannot rule out other
naming conventions, ambiguous keys, partial matches or defects beyond the limit.

From `packages/engine`, run
`uv run --extra trial python -m trial.check_join_profiles --port 18081` against
a local test instance of Trino. It generates both relations in the query and checks
empty inputs, changes of type, nulls, duplicates, partial matches and one million
references. It creates no tables. The ordinary engine suite also checks the aggregate
against direct counts over 54 datasets plus 64 additional generated populations, using
SQLGlot and SQLite without a Trino client. The [relationship checks](../../docs/trials/T-001/native-repeat/join-integrity.md)
compare each observation with both column profiles. Contradictions stop a named check
and suppress an optional finding. A provider outage stops discovery in either case.

## Native proposals and drafting

Discovery keeps each distinct, in-scope property and column pair. An unrequested
property or a malformed column cannot add a binding or cause a relationship probe.
Two competing columns remain separate proposals for review.

Both the draft and answerability checks receive the caller's permitted catalog.
A nonblank concept or property definition appears as a JSON string on its own binding.
The model is told to use it only as data and to preserve every separate condition.
The release still controls which columns and joins the validator accepts.
Supply a catalog filtered for the caller, including the text of its definitions.

A yes needs a JSON boolean and no missing elements. A no needs a nonempty list of
named gaps. An incoherent verdict fails drafting before planning. The standalone
answerability check raises `EngineUnavailableError` for such a verdict.

### Example values for a question

Native drafting and answerability request examples only for current columns bound
to properties without explicit states. The source receives the selected columns
once per table in that call. A retry reuses this context. A new question reads
fresh profiles, even after discovery or a question about the same table. The
source supplies no revision or access token that would make reuse safe.

The engine omits examples for ambiguous fields, mismatched profiles and
inconsistent counts. Duplicate table or concept bindings that make the mapping
ambiguous, or duplicate column names at either end of a join, raise
`EngineUnavailableError` before a model call. Several concepts may still use the
same table. The full set of unambiguous types remains available for checking joins.

### Which columns a draft can read

A visible concept may have no visible fields. The validator allows `COUNT(*)`
on it and checks every physical column reference against the caller's release.
Name physical columns explicitly. A source wildcard or a positional list of
column names can select fields absent from that release. A wildcard over an
explicitly defined subquery is still available. A top-level sort may name a
unique output, including a parenthesized name. Grouping and aggregate filters
use input fields even when a result has the same name.

Native drafting can retry a rejected projection. The trial checker applies the
same validation to provider SQL before its own plan and read. That check cannot
undo execution already performed by a provider.

### Stored state values

The native prompt uses Trino string literals for simple state mappings.
A stored apostrophe becomes two apostrophes inside the literal. Labels
with separators or surrounding whitespace, and values with nonprinting
characters, use a single JSON list of `label` and `value` pairs. Both native
question paths preserve the order of the supplied mappings.

### When a provider cannot give a verdict

The native adapter accepts a single final assistant message. A provider may
omit the finish reason. An explicit reason must be `stop`. A refusal, a tool call,
a truncated message or duplicate JSON fields cannot establish a catalog gap
or supply SQL. An unusable response stops that draft. The engine can still
ask for a correction after a catalog or planner rejection of complete SQL.
It keeps the planner's error text out of the next prompt. A reminder to preserve
the exact spelling of a reference survives a later rejection without carrying
forward older SQL. Invalid optional confidence values are discarded.

Only decoded content can give the verdict. The wrapper, choice, message and
content must agree that the response is complete. A second answer, execution
claim or failure marker cannot authorize a plan or establish a catalog gap.
Each missing name must be distinct and cannot be an exact visible concept,
relationship or property label. Use `Concept.Property` when a property is
missing on one concept and exists on another. Names outside the current
projection have no effect. This check uses names and cannot infer synonyms.

NVIDIA coverage describes the provider's own model. It grants no release access.
A score and the configured threshold must be numbers from zero through one.
A score below the threshold needs at least one named gap. Named gaps always
prevent a yes, even at a lower threshold. A full score with gaps is inconsistent.
The optional coverage field is null when converting the
score to a floating point number would change the decimal shown.
Unavailable or contradictory evidence raises `EngineUnavailableError`.

Run `uv run pytest -q tests/test_answerability_evidence.py tests/test_completion_boundaries.py`
for both adapters with intercepted HTTP responses.

### Release bindings before drafting

Both adapters check the supplied release before drafting or assessing
coverage. A missing or ambiguous binding raises `EngineUnavailableError`
before a provider request or metadata lookup. Standalone SQL validation
returns a failed check. Neither outcome is evidence of a missing business
concept. If current metadata conflicts on a table identity or join key,
the native adapter stops after the lookup, before requesting examples,
a model response or a plan. Duplicate metadata for a non-join column
suppresses that field's examples instead.

Concept and relationship labels are unique within the release. Property
names are unique within a concept. These name checks ignore differences
in case and surrounding whitespace. A relationship must name the exact
concept and table of each endpoint. Distinct concepts may share the same
table and differently named properties may use the same physical field.
Conflicting spellings of a table or column cannot decide which fields or
types apply. Unrelated properties whose parents are absent stay outside
the prompt and grant no columns.

The trial reference identifies a relationship's parents by table and so
requires a single concept per table. This extra restriction belongs to
the trial file. The NVIDIA adapter still drafts and runs against its own
model. Checking the supplied release first cannot constrain that separate
execution path.

### Mixed text and integer joins

For a known mixed pair, the native prompt shows the approved relationship as
`text_reference = CAST(integer_key AS VARCHAR)`. Converting the reference to
an integer can collapse a padded identifier and an unpadded identifier into
the same key. Both the join profile and the draft should compare their text.

The validator follows column names through common table expressions, derived
tables and single-column subqueries. It checks equality, membership, simple
CASE, NULLIF and corresponding positions in INTERSECT and EXCEPT. A UNION
contributes values from both branches without requiring a match. Paired bounds
and negated comparisons on mixed keys also need the exact representation.

The integer side needs an unbounded text cast. Repeating this cast or widening
a known integer to BIGINT first preserves its spelling. Turning a reference into
a number, limiting its length or trimming it sends the draft back for correction
before planning. The normal attempt limit still applies. Current column metadata
takes precedence, with known release types retained for missing fields.

The mixed-key rule needs both types. It follows selected keys through MIN, MAX,
MIN_BY, MAX_BY, arbitrary values, first, last, nth and neighboring values, and
indexed array aggregates. These results cannot supply a direct link between rows.
Counts, ranks and independent date aggregates retain their own meanings.
Multi-column membership subqueries remain unsupported. The check cannot establish
general equivalence of SQL expressions. The recorded T-001 release lacks column
types and its historical scores stand.

### Required links in drafted joins

Each explicit join must require a key comparison between its two inputs.
Use `ON` with an approved equality or name the key in `USING`. Add filters
with `AND`. Every alternative of an `OR` or key membership list must still
require an approved link unless another conjunct already supplies it.
A key equality in a different query, a previous join or a later `WHERE`
cannot supply that link.

The check follows each occurrence of a table, including repeated aliases.
A literal, aggregate, scalar lookup or transformed key cannot establish a
link through a projected name. All branches of a union must carry a key.
A direct conversion to BIGINT may widen an integer. When both key types
are unknown the historical conversion is still admitted, without a claim
that it preserves spelling. The mixed-key rule above applies once the
two types are known.

A natural join depends on matching physical column names outside the
visible release. A null-safe equality alone could join two missing keys.
Both require an explicit ordinary key comparison instead. The check is
conservative and does not prove equivalence of arbitrary SQL expressions
or guarantee that the approved relationship is unique in the data.

## Scoring T-001

For each new run the trial records the truth file fingerprint.

### Discovery

For each named concept and property, coverage asks if the result includes its true binding.
Precision counts every distinct proposed location for that name once. Repeating the same
location with different evidence changes neither measure. A row with several alternatives
lists them in sorted order under `proposals` and leaves `proposed` null. A single binding
keeps the original `proposed` field. Join coverage is separate. A defect needs the expected
kind, source, schema, table, column and count. The trial accepts either a repeated key or
a near-unique column for the two planted repetition checks. Contradictory counts
receive no credit. For join findings, the checked target includes the table, column,
number of matching rows and number of distinct missing keys. Both endpoints must
match. The type mismatch also needs the expected overlap. The orphan count must
reconcile with the invoice line population and the number of missing invoices.

### Ranked NVIDIA suggestions

The adapter considers only terms with one fully resolved table in scope. Each
attribute must belong to that term and map to a column on that table. The first
eligible suggestion wins. An empty list supplies no binding. An unusable response
stops retrieval. A composite key needs distinct columns on its own table.

Run `uv run pytest -q tests/test_nvidia_grounding.py tests/test_nvidia_ranked_properties.py tests/test_nvidia_coverage.py`
for isolated adapter and export checks. See the [fixed-response comparison](../../docs/trials/T-001-engine.md#ranked-discovery-on-the-selected-parent)
for the scope of the measurements.

### NVIDIA export coverage

`uv run python -m trial.nvidia_coverage` reads one export from the local trial backend.
It measures the model before retrieval. When several terms describe a table,
coverage considers all their valid attributes. A relationship must reference an
attribute on its own parent. The report carries the reference data fingerprint
and the SHA-256 of the UTF-8 snapshot. The ignored `.engine/logs/nvidia-export.yaml` file
preserves those bytes, including line endings. Compare its digest with `export_sha256` in
`docs/trials/T-001/discovery-nvidia-coverage.json` before using it as evidence. Run one
writer at a time. A later successful run replaces the local archive and the report.
A parse failure, a missing or invalid term name, or an export with no catalog tables
stops the run before either write.

### Drafting

The NVIDIA adapter takes SQL only from the final `result.answer.sql_code`. Earlier
`sql` events announce attempts. A later answer may change the statement or give up
on it. An interrupted stream without a result, or an empty result following a SQL
preview, leaves execution unknown. The adapter also reports unknown execution
(`executed_by_engine: null`) for an explicit failure or an answer without final SQL.
The checker reads nothing and the question stays in the denominator. A complete answer needs no chart event or closing marker.

The checker validates the draft
against the release catalog and checks the final text again if it adds a Trino catalog or
reformats the query. Both the standard and hybrid trials then ask Trino to validate
that exact statement with `EXPLAIN (TYPE VALIDATE)` under the checker identity
`t001_check`. A rejection or an unavailable planner stops the read. A successful
plan adds one statement to the trial's own workload per read. This checks whether
the statement can run. It does not estimate its cost or limit rows moved across sources.

The trial expects one row containing only the boolean true. An empty, malformed
or negative result stops the read. The native loop retries a complete Trino
`USER_ERROR` only for `SYNTAX_ERROR`, `TYPE_MISMATCH`, `EXPRESSION_NOT_AGGREGATE`,
`FUNCTION_NOT_FOUND`, `COLUMN_NOT_FOUND` or `AMBIGUOUS_NAME`. An unknown error,
denial, timeout or incomplete diagnostic stops the attempt without identifying
a missing concept. The adapter returns a fixed notice and keeps the driver
message private. Run `uv run --extra trial pytest -q tests/test_plan_validation.py`
to include all driver-specific tests.

New SQL records have a `plan_validated` field. It is true after validation, false when
the plan was rejected or unavailable and null when the catalog prevented planning.
The checker records a failed read separately even after a successful plan. Historical
rows without the field still use their original evidence. The `executed_by_engine`
field describes earlier work by the adapter's engine, which this check cannot undo.

A fresh figure must be one finite numeric cell. A matching number earns no credit if
the catalog check or query failed. Stored decimal strings keep their original format.
Scoring and replay require explicit catalog and execution evidence. A failed
request, an invalid attempt count or conflicting answer and refusal fields
disqualify the result. A failed replay preserves known prior execution.

The trial also checks each numeric answer against the required catalogs
listed in the question. It traces the single output in the release-validated
query, including rows counted, subquery filters and selected fields. A label,
a comment, a provider table list or an unused query block cannot supply a
missing catalog. A source mismatch leaves the plan, observed figure, release
and execution records intact. Refusal grading uses the named gap instead.

This is a static check on a copy of the query. It does not change what the
trial plans or reads, select an engine, or add database queries. It can miss
a real dependency, for example when an outer join changes the number of rows
without using a field from the optional side. Seeing all required catalogs
also cannot establish that the draft matched the right records. The
[invoice comparison](../../docs/trials/T-001-engine.md#source-evidence-for-a-matching-figure)
checks record identities independently. Run the offline regressions with
`uv run pytest -q tests/test_source_evidence.py tests/test_trial_invoice.py`.

Each T-001 refusal question has one reference gap. Credit requires a reason,
confirmed non-execution and one complete matching label. The scorer allows
case changes, spaces, underscores, hyphens, common English plurals and an
ID or key suffix. Four reviewed descriptions cover two reference concepts,
including the two longer archived replies. Q14 also recognizes the qualified
form `Invoice.Payment date` when Invoice exists and the field is absent.
A visible reference concept invalidates an archived gap, including an alternate
label for that concept. The scorer can miss synonyms.
It checks the structured gap and the presence of a reason. It cannot verify
the meaning of arbitrary prose. The engines and the hybrid selector never
receive these scoring aliases.

Run the evidence checks and both independent sets of refusal examples with
`uv run pytest -q tests/test_draft_evidence.py tests/test_refusal_holdout.py tests/test_refusal_replication.py`.
The first set has 192 cases and the second has 528.

The NVIDIA adapter currently returns only text when it has
no SQL. Such a response stays unconfirmed and earns no refusal credit. Transport errors and
unreadable responses leave execution status unknown and the trial continues with the next
question. Engine errors and exhausted retries count as failures. Fresh runs and
`trial.rescore` share this rule. The offline tests score each recorded answer against its
saved expectation without rerunning the engines or modifying the evidence.

### Verifying both original reports without writing

From `packages/engine`, run `uv run python -m trial.check_drafting` with
the matching reference at `.engine/refdata-out/truth.json` in the repository
root. Alternatively pass `--stdin` and supply the same JSON on standard input.
No provider, Trino connection or report writer is involved.

The command rebuilds the reference release. It checks each submitted query,
including incorrect answers, first as saved and again if the trial qualifies
its table names. A saved rejection must also agree with the actual check.
The rescorer and hybrid replay use the same checks before accepting a batch.
A binding cannot extend the trial beyond its four configured catalogs and
schemas. All commands check the full reference, including unused bindings,
and match each state to the exact concept, table and column. Fresh drafting
and glossary preview do this before setting the run label or contacting
an adapter.

No checker plan or figure is possible for absent or rejected SQL. A provider
can have executed a statement even if the trial withheld it. Older reports
without a separate plan marker remain readable. A recorded plan failure
cannot support a figure.

The command checks each question against the reference, including its text,
origin, expected value and recorded judgment. It compares the totals only
after checking the rows. It prints results only when both reports agree with
the reference and their own totals. A changed answer that still deserves
the same score may pass. This does not run the SQL or prove a report's origin.

A count must match exactly. Amounts allow one cent in either direction.
Rates accept percentages from zero to 100 and shares from zero to one,
rounded half up to a tenth of a percentage point. A small value can have
both interpretations. The reference supplies percentages in tenths.
Duplicate reference entries for a requested measure stop verification.
Run the offline comparisons with `uv run pytest -q tests/test_check_drafting.py tests/test_numeric_boundaries.py tests/test_numeric_replication.py`.

### Keeping the original controls

`trial.run_discovery` and `trial.run_drafting` keep an existing full report.
Each complete repeat, including a run with failed answers, prints its new path
under `.engine/runs/` in a separate directory at the repository root.
When there is no primary report, the writer publishes the complete file
under `docs/trials/T-001/` without replacing an existing entry. If the archive is
unavailable, the writer warns and keeps the run under `.engine/runs/`.

From `packages/engine`, compare a complete repeat against the other archived
control using the file printed by the runner.

```text
uv run python -m trial.check_drafting --native-report "path/to/drafting-native.json"
```

Use `--nvidia-report` for NVIDIA, or give both options once each. The same
reference, engine and question checks apply to both reports. A selected
report appears as such in the output. The verifier never promotes a repeat
to a primary report. It also accepts `--stdin` for the reference.

Run live provider trials separately when they share a log directory.
Separate result files do not isolate the shared load and spend labels.
The paths for partial and metric-context runs are unchanged. Explicit
rescoring still rewrites files in a disposable checkout.

### Replaying stored results

From `packages/engine`, put the matching reference truth file in
`.engine/refdata-out/truth.json` at the repository root. Run the offline scorer with the
base engine dependencies. It needs no Trino client, provider or running database.

```text
uv run python -m trial.rescore drafting-native drafting-nvidia
```

Use a disposable checkout for this command. It updates the selected JSON files in
`docs/trials/T-001/`. Preserve the historical files. The original `discovery-native`
file lacks join targets and cannot be rescored in place. Use the hybrid replay to
remeasure joins for both controls on the same reference sources.

The scorer prepares the entire selection before writing. It rejects duplicate
JSON fields, nonfinite numbers and numeric literals that would lose precision
when saved. Each file must match its recorded run, engine and reference data
fingerprint. Drafting requires the complete question set, with the original text, kind and
origin for each ID. A mismatch stops the replay. Restore the matching reference data before
trying again. A correction that changes the fingerprint needs separate evidence and review.

For live drafting, `--only Q08` writes to `.engine/partial/` and adds `-partial` to the run
label for the load and spend reports. The partial run needs its own label, so it refuses
`T001_KEEP_LABEL`. Run these checks separately from other trials that share the log directory.

```text
cd packages/engine
uv sync --extra trial
uv run pytest
uv run ruff check .
uv run pyright
```

### Delivery rates on new inputs

From `packages/engine`, run `uv run python -m trial.check_delivery_rates` for SQLite.
Use `uv run --extra trial python -m trial.check_delivery_rates --port 18081` only with
a disposable local Trino. Both commands recheck the archived Q04 and Q05 proposals
against the October delivery definition. Each replaces only its corresponding
`.engine/partial/delivery-rates-{sqlite,trino}.json`. A separate diagnostic shows
how excluding orders with no promise affects the denominator. No model or source
database is needed. The test suite checks the local results against the archived
Trino run, including excluded counts and rates with no eligible records.

### Shared metric definitions

Preview the question text from `.engine/refdata-out/truth.json` offline. From
`packages/engine`, run both commands and inspect the definitions and exclusions.
Use the same selection for both engines. Omit `--only Q04 Q05` to preview all 15.

```text
uv run python -m trial.run_drafting native --preview-metric-context --only Q04 Q05
uv run python -m trial.run_drafting nvidia --preview-metric-context --only Q04 Q05
```

Only on the authorized synthetic trial stack, replace `--preview-metric-context`
with `--metric-context SHA256` using the full shared `input_sha256` from the previews.
That starts real engine calls. Keep `T001_KEEP_LABEL` unset and run one engine at
a time. The check covers the question IDs and wording with definitions, the release
catalog, the local scoring key and the data fingerprint recorded in the reference
file. Only the local check uses the scoring key. Verify the running data and each
engine's configuration separately.

Even a full context run writes to
`.engine/partial/drafting-{engine}-metrics-{first 12 digest characters}.json`.
Each file records the full fingerprint. Save it before repeating an identical run.
Leave out both context flags to keep the original questions and run behavior.

### Comparing property proposals

From `packages/engine`, run `uv run python -m tests.test_property_comparison`
to print the counts for the archived proposals and three synthetic sets.
`uv run pytest -q tests/test_property_choices.py tests/test_property_comparison.py`
checks scope, conflicts, attribution and the recorded measurements. The selectors
receive the requested labels and suggestions. Only scoring sees expected columns.
The names experiment reproduces a failed tie-break rule and stays separate from
the revised trial. See the [tradeoffs](../../docs/trials/T-001-engine.md#conflicting-property-proposals).

### Sharing join counts on a frozen trial

Only when all four synthetic sources stay fixed throughout the comparison,
add `--frozen-joins` to `trial.run_hybrid`. This writes
`.engine/partial/hybrid-replay-frozen.json`. Without the flag, each control
submits all its own checks. The timestamp and reference fingerprint alone
cannot guarantee that a running database stayed unchanged.

Within that run the discovery reader can reuse an aggregate for the exact
same pair of three-part tables and columns in the same direction. Each control
still validates the inventory and has its own limit of eight additional
reference checks. The report's `join_probes` gives requests, reused counts
and submissions per control. The first requester pays for each read. Use the
default mode to measure the cost of each control independently. Standalone
discovery, draft plans and reads do not share these counts.

Run `uv run pytest -q tests/test_frozen_probes.py tests/test_probe_replication.py`
for scope, order, repeated queries, changed data and independent SQLite checks.

### Hybrid replay

Run only on the synthetic T-001 stack. Use a matching truth file, four populated
catalogs, the contracts declarations and the trial's read-only Trino rules. This
reuses historical proposals, runs serial aggregate queries and validates selected SQL
before reading its figure. It needs the trial extra and no model endpoint.

From `packages/engine`, run the following command with the local trial port. The
default is 18081. The recorded isolated run used 18087.

```text
uv run --extra trial python -m trial.run_hybrid --port 18087 --event "Goods receipt" posting posted "A goods receipt is the posting in the warehouse system when the goods are counted in at the dock."
```

The runner reads `.engine/refdata-out/truth.json` in the repository by default. To
use the exact truth of the isolated stack, pipe that volume's `truth.json` to the
command and add `--truth-stdin`. The loader's data fingerprint must match the one
in [T-001](../../docs/trials/T-001-engine.md#hybrid-replay). The run writes
`.engine/partial/hybrid-replay.json` only after all checks complete. Save that file
before repeating if you need to keep an earlier experiment. The trial reports
agreements, choices from each source and properties awaiting review separately.
The historical replay
stays under `docs/trials/T-001/hybrid/`.

Omitting `--event` skips the separate workshop interpretation. A match never
overrides the primary refusal. The event check now requires an unambiguous concept,
a single status gap and one property checked with `IS NULL`. The archived Q10
alternative also counts blanks and no longer qualifies. Run
`uv run pytest -q tests/test_receipt_notes.py` for the offline receipt checks.
For the Trino comparison, call `measure` from that module with a reader that runs
`plan` before `query` under `t001_check` on an isolated local test instance.
