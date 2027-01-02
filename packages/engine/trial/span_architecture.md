# Multistage analytics: span composition (wave 0 trial T-001)

Status: research trial only, opt-in. Entry point: `trial/span_path.py`. Nothing
here is wired into a product path, the shared policy, sources or benchmarks.

Earlier files changed by this trial:

- `synth_architecture.md`: only the wording of unmeasured claims;
- four trial synthesis helpers, each through explicit keyword arguments that
  default to off, so the established synthesis baseline is unchanged unless the
  span path passes the setting:
  - `synth_ground.ground(..., windows=False, opened=False)`, and the
    default-false fields `Bound.window` and `Grounded.restated`;
  - `synth_program.parse(..., windows=False)`;
  - `synth_check.precheck(..., windows=False)` and
    `verify(..., windows=False, wording=None)`;
  - `synth_lower.lower(..., windows=False)`.

No shared production module, release, compiler or admission check is changed.

The author of these modules does not run them. Test outcomes are reported by QA
runs against each revision; this document states what the code does, not measured
results. Any change since the last QA run is unverified until it is run again.

## Why

The prior branch was reported to offer a calculation for only 1 of 12 hard numeric
questions of a familiar historical diagnostic. That figure comes from the owner's
QA; it was not measured here, and no benchmark material was used. Reading the
earlier synthesis path (`synth_architecture.md`) shows where multi-clause
questions stop even when every word is released or closed vocabulary:

- the bounded builder (`synth_build`) enumerates a role for every value run and
  number, so it gives up above four units (`MAX_UNITS`) or twelve checked
  candidates, and its shapes exclude subtraction inside a grouping and a
  comparison beside other conditions;
- when the builder gives up, the model is asked to write a program in a new
  grammar, which is free generation;
- "how many more A than B" has no reading: it is bound to a comparison test.

The span stage keeps every earlier check and adds what was missing between
grounding and checking: one typed reading of whole clauses. Roles come from
clause structure, so a multi-clause question yields a few alternatives instead of
a product of roles, and the model only chooses.

## Pipeline

```
question + release
  │  earlier outcome (base)        hazard, held, stage, prior, options, program, abstain, open
  │  span_normal.normalize         lexical normal form, or the typed chart's restatement
  │                                (span_chart, only where the lexical form composes nothing)
  │  span_canon.canonical          closed operator constructions → existing cues
  │  synth_ground.ground           unchanged grounding of the canonical text
  │  span_frame.read               typed spans, bindings, complete coverage
  │  span_compose.programs         product of the frame's alternatives (≤ 64 texts)
  │  synth_check.precheck/verify   unchanged chain, every text (≤ 12 past the pure checks)
  │  span_guard.violations         semantic obligations, on span AND inherited plans
  │  policy                        earlier unchanged | span | guarded (safe earlier + span) | refused | abstain
  ▼  model: {"choice": id}, {"missing": name} (abstain only) or {"skip": true}
  │  synth_path._answer            one content channel, grammar, obligations, admission
  │  span_guard again              on every admitted decision of a reused earlier wire
  ▼
typed plan → widened(typed, r) → shared assess          (no model SQL, no model number)
```

### Earlier outcomes and the policy (`span_path._plan`)

| base | what the earlier wire does |
|---|---|
| `hazard` | a place outside the release or an unprovable qualifier |
| `held` | an earlier named missing fact, or an earlier reader raised |
| `stage` | a stage review (a choice) |
| `prior` | a compose review (a choice) or one checked frame plan on the compose wire |
| `options` | built synthesis options (a choice) |
| `program`, `abstain`, `open` | a written program, an abstain request, nothing |

1. `hazard`, `held`: the earlier wire, unchanged. A hazard is never overridden and
   a named gap is never replaced.
2. An earlier choice: every option's exact plan is checked by `span_guard`.
   - All pass: the earlier wire is kept unchanged (`earlier`). Whether it shares
     a plan with the frame is recorded in `audit()["inherited"]`, not required:
     equivalent plans can differ in structure (a kept place versus the same place
     on both sides of a comparison).
   - Any fails: the request offers the guard-clean earlier options plus the
     frame's verified, guarded options, at most six (`guarded`). Only frame
     options remain when none is safe (`span`), and only the skip when nothing is
     left (`refused`).
   - The bounded builder's guarded options (`synth_build.build`, full
     `synth_check` chain) are added beside the frame's, so a correct reading of
     wording the frame does not read stays reachable.
   - A kept earlier option is decided and described exactly as its own wire
     decides and describes it.
3. One checked frame plan on the compose wire: kept unchanged when guard-clean.
   When unsafe: the span request if it composes, else the builder's guarded
   options, else the earlier wire with guarded decisions.
4. `program`, `abstain`, `open`: the span request when it composes. Otherwise:
   - `open` offers the bounded builder's verified, guarded options if any;
   - an abstain lists every possible missing fact (`span_gaps`, every earlier name
     that may name data, `span_gaps.fact`);
   - any other wire stays.

Whenever an earlier wire is reused, every admitted decision is checked again on
its exact plan. A broken obligation gives `blocked` (attempted), and `program()`
returns None.

## Semantic obligations (`span_guard`)

Each obligation reads the original question's linked tokens and the exact typed
plan. Each can only refuse; a plan with an incomplete predicate or grouping is
refused, never repaired.

| name | wording | the plan must |
|---|---|---|
| `wording` | any | meet `stage_path._violates` |
| `polarity` | any absence | match the plan's zero-admitting conditions to the written absences one to one, on the restatement and on the question's own lexical wording |
| `contradiction` | any | leave some row possible. A field must not equal two values, and integer bounds must leave a value (not "cents < 0 and cents > 100"). This holds in one conjunction, in successive row filters before a regrouping, and between those filters and each conditional aggregate (`count_if`, `if`) of a later group, window or parent rollup, which would be forced to zero. A filter after a window is not applied to it. "Or", "!=" and comparisons of two fields never conflict. |
| `comparison` | a comparison cue with no number after it: "than", "exceed…", "above", "over", "beyond", "below", "under", "outnumber…" | compare two computed measures (or a measure and the parent amount); a co-occurrence or a filter is refused |
| `difference` | "how many/much more/fewer/less … than" | subtract two computed measures; a test is refused |
| `unsupported:universal-days` | a universal day quantifier anywhere in the sentence of a condition in a question about entities, across commas ("more than once, every day", "two Drift checks each day", "per day", "daily"); a sentence-initial "For each day," is a per-day report | nothing: declined on every route |
| `unsupported:separate-grain` | a qualified peak with any reporting unit other than the entity, however introduced ("by network", "in any network", "for a network", "on the same day") | nothing: declined on every route |
| `unsupported:negated-day` | a negative operator ("never", "did not", "without", "no") whose scope contains a one-day phrase, except a counted absence joined by "and" to an earlier positive event "on the same day" | nothing: declined on every route |
| `unsupported:negated-conjunction` | a negative operator whose scope contains "both" | nothing: declined on every route |
| `unsupported:signed-peak-scope` | a peak of a signed total with a row condition and no written group condition | nothing: declined on every route |
| `peak-eligibility` | a peak of a signed total | range over exactly the written groups (every group, or the written group condition), read from the plan's own filters |
| `unsupported:day-grain` | a one-day phrase that closes one clause of a population whose other clause has its own conditions ("with exactly two Drifts had at least three Leaks in a day") | nothing: declined on every route |
| `daily` | entities and one calendar day ("on the same day", "on any one day", …) | group by entity and day together somewhere, never by day without entity, and report distinct entities when entities are counted |
| `order` | an ordering word: after, before, later, earlier, following, subsequent, prior, preceding, since, until | state exactly the date relation of each cue: direction, strictness, offset or window, and anchor (see below) |
| `absence-order` | "no / without / never / zero / did not …" scoping a time-ordered relation in its own condition | nothing: declined on every route (whether an entity with no anchor event qualifies is not written, and "no" over the relation is never the existence of its negation) |
| `scope` | the frame reads a population qualified by conditions with a separate report | keep qualification-only values in the qualification and report-only values in the report, in both directions (`span_scope`) |
| `unsupported:<reason>` | the frame refuses with a binding reason (absence or universal over an anchor, a sequence) | nothing: declined on every route |
| `parent-once` | any | sum a parent amount only at parent grain, once per parent, never over child rows |
| `unreadable` | — | be a readable typed plan for a readable question |

The `order` obligation compares the plan's actual date relations with the
wording's cues (`span_guard.relations`, `cues`, `_fits`).

**Date points and their provenance.**

| point | kind |
|---|---|
| `day` | the event's own day |
| `opened` | its parent's opening day |
| an output that is the min of event days (of matching rows only, if any) | `first` anchor |
| an output that is the max of event days | `last` anchor |
| an output that is the min or max of opening days | parent `cohort` |

Any other output is not a date point.

**Relations.** A comparison between two points ("day > v0", "day >= opened") or
`["days", start, end]` against an integer is reduced to integer bounds on later
minus earlier. The compiler reads `days` as end minus start in days. Bounds are
intersected per pair of points, only inside one conjunction:

- one "and";
- one conditional aggregate's predicate;
- the successive row filters of one step list before a regrouping.

Bounds from unrelated predicates are never combined. A relation only between
opening days (a cohort window such as "opened in the 8 days starting with the
earliest request day") is not an event relation and is never matched to an event
cue.

**Cues.** Each temporal cue gives a direction, a form and an anchor (what the
reference day is: a first or last event, or the opening):

| wording | d = event day − reference day |
|---|---|
| after, later, following, later than | d ≥ 1 |
| on or after, no earlier than | d ≥ 0 |
| before, earlier, prior | d ≤ −1 |
| on or before, no later than | d ≤ 0 |
| the (next/previous) day (immediately) after/before, the day following | d = 1 (d = −1) |
| exactly N days after, N days after | d = N |
| within N / at most N / no more than N / in the (first) N days after | 0 or 1 ≤ d ≤ N |
| less than N / fewer than N days after | 0 or 1 ≤ d ≤ N − 1 |
| between M and N / from M to (through) N / M to N / at least M but at most N days after | M ≤ d ≤ N |
| at least N / N or more / more than N days after | d ≥ N / d ≥ N / d ≥ N + 1 |
| since, until | either strictness in their direction |
| about / around N days | nothing exact: refused |
| "then", "afterwards", "subsequently" between conditions | a sequence: refused on every route |

These readings follow the earlier relation route (`relation_time._intervals` and
`_distance`). "Before" mirrors each into negative days. An adjacent day (d = ±1)
is always distinct from every later or earlier day.

**Sequences.** "at least 2 X and then a Y" orders two conditions in time. No form
of this path states that sequence: the frame refuses it
(`frame:sequence-of-conditions`), and the guard refuses every plan for it on every
route, inherited choices and written programs included. It is never read as
co-occurrence; without "then", co-occurrence stays reachable.

An offset is read only from a day word directly before the cue with a count or
"the" before it. A count of events before the cue ("at least 2 Leak checks after
…") is not an offset. "later than" and "earlier than" are temporal, never a
measure comparison.

**Matching.**

- Every cue needs one relation whose reference has the cue's anchor kind and
  whose bounds are exactly the cue's.
- Every event relation must fit a cue.
- There may be no more distinct event relations than cues: two different
  relations for one cue are ambiguous.

So an exact or bounded day is never widened to an unbounded interval, lost or
added strictness is refused, a missing offset is refused, and the wrong direction
or the wrong anchor (a last event for "first") is refused.

**Where it applies.** The same check runs on direct, computed and inherited plans:

- span options;
- the bounded builder's options (`_built`);
- every option of a guarded or replacement wire;
- every admitted decision of a reused earlier wire.

A guard-clean single checked plan on the compose wire is kept unchanged; it is
never replaced by a span or builder reading.

**Absence over an ordered relation.** `absence_over_order` reads back from each
temporal cue, after any day offset or window written before it, to the start of
its clause or to the quantifier that opens its condition. Passive verbs ("were
recorded"), relative words ("that were"), alternatives ("Leak or Passed") and value
conditions ("at Ridge") between the quantifier and the cue never end the
condition.

The condition is absent when any of these holds:

- it contains a negation ("no", "without", "never", "zero", "none", or "not"
  before a verb or quantifier);
- a quantifier is negated across auxiliaries ("never had a", "did not have any");
- it contains a universal ("only");
- its count admits zero ("0", "at most 1", "fewer than 2", "no more than N",
  "N or fewer").

A positive quantifier ("a", "at least 2") ends the scan without absence. So does
a separate clause or condition. A number that bounds an amount ("costing more
than 0 cents") is not a count. "no later than" is a cue, and "not at Ridge" is a
value negation.

For absent wording every plan is refused on every route:

- the existence of the negation (`any(not X and after …)`) answers another
  question;
- a zero-admitting count would count entities without any anchor event;
- what such entities should count as is not written.

The frame refuses the same wording (`anchor-under-absence`), and that refusal
binds too (below).

**Qualification versus report scope (`span_scope`).** One structural comparison
of two small representations governs every candidate on every wire: span
options, builder options, guarded replacements, kept earlier choices, an inherited
checked plan, and every decision of a written program or other reused wire.

- **The question's verdict** (`span_scope.verdict`) comes from the clause frame:
  - `frame`: every released value is placed by phase, from the frame's own
    program fragments read with the program language's lexer. It is bound only
    to entity qualification, only to the reported rows, or to both (kept rows, or
    written on both sides). It is mapped to its released row test (a nested list
    from grounding). Values written in every condition are recorded too.
  - `unsupported`: a binding frame refusal (`anchor-under-absence`,
    `sequence-of-conditions`). Every plan from every route is refused as
    `unsupported:<reason>`.
  - `unknown`: no frame (with the frame's reason, e.g. `clause-boundary`).
- **Which proof decides** (`span_guard.scope_obligations`, from one shared reading;
  see "The shared semantic reader" below):
  1. a binding refusal refuses every plan;
  2. a grouped frame with checked reference readings: the plan must be equivalent
     to one of them;
  3. otherwise, for a question that qualifies a population: the role proof
     (`span_reader.obligations`). This covers a frame that raised, could not
     compose, or yields no reference. A per-entity grouping proves nothing, and
     no builder is re-run to judge a plan (the earlier builder-based
     "independent" proof is removed);
  4. a flat question: the phase obligations under a flat frame, or the weak rule
     without one. Calendar-day groups and kept ties keep their dedicated `daily`
     and `order` obligations instead of step 3.
- **The plan's phases** (`span_scope.phases`) say where each predicate acts:
  - `pre`: row filters before any per-entity aggregate, and the anchors they
    reference. These restrict both qualification and report.
  - `qualify`: the predicates of the aggregates the qualifying conditions read
    (post-aggregate filters, parent filters, rollup tests), followed through
    every referenced output and anchor.
  - `report`: the predicates of the aggregates the result reads, with their
    anchors. Also row filters after a per-entity window, and every row filter for
    a plain row count.

  A value is present in a phase when its released test is a structural subtree of
  a predicate there. Nothing is compared as text.
- **Obligations under a grouped frame** (`span_scope.problems`):
  - entities are qualified by an aggregate: parent grain, or a group or window
    keyed by entity with a count or total. A window of first/last days alone
    qualifies no one;
  - a qualification-only value qualifies the entities and never restricts the
    reported rows or every row. Exception: with an entity or parent-amount report,
    a row filter before aggregation is equivalent when the frame writes the value
    in every condition **and** the plan's own conditions are proven to exclude an
    entity left without matching rows (`fails_empty`). A zero-admitting condition
    ("no", "at most", "fewer than") never takes the exception;
  - a report-only value restricts the reported rows and never the qualification or
    every row, so it can never become a mere existence or threshold check;
  - shared values may stand anywhere.

A guard-clean inherited plan that breaks any of these is unsafe. The policy then
offers the frame's verified option (merged with any safe earlier options).

**Proven equivalence to a checked frame reading (`span_scope.structure`,
`equivalent`, `references`, `proven`).** Phase placement alone flattens values
across a phase. It cannot tell:

- a count of events that each meet an amount bound from a count plus an
  independent second condition;
- a bound on a sum from a bound on each event;
- which threshold a modifier belongs to.

So under a grouped frame the guard now asks for a proof. The candidate must be
equivalent to one of the frame's own readings: every frame program that passes
the pure checks (syntax, meanings, unit, wording) and lowers. Composition still
runs the full chain before offering anything.

The proof compares one restricted normal form of each plan:

| part | normal form |
|---|---|
| grain | `entity` (a group keyed exactly by entity, or an entity window with aggregates) or `parent` (a rollup); an empty or other key has no form |
| aggregate | (kind, field, predicate); predicate = the row filters before it ∧ its own condition, as a sorted tuple of normalized atoms |
| condition | (bound, operator, aggregate, signed integer) or (compare, operator, aggregate, aggregate | parent amount); `> n` is `≥ n+1`, comparisons oriented |
| parent condition | a normalized atom on the parent row (a region) |
| report | entities, the parent amount, the total of one per-entity value (an aggregate, a difference, a peak) at one row per entity, or the total of a row field over the qualifying entities' rows after a window |
| support | which entities exist before any condition: `("rows", P)` for the entities with a row passing the row predicate P where they are first aggregated, `("parents",)` for every parent (a left join with zero counts and sums) |

Three facts are proven, not only predicates:

- **input**: each aggregate's kind, field and full row predicate, each condition,
  parent condition and report are equal;
- **output grain**: a per-entity value is totalled once per entity. A window keeps
  detail rows, so a per-entity count it writes on every row and then sums is a
  count times the entity's row count. Such a result has no normal form. A window
  after a row filter of reported rows has none either (it reads fewer rows than
  its predicate states);
- **entity support**: the supports are equal, or every entity in only one of them
  fails the conditions. Equal normal forms put both supports' row predicates
  inside every aggregate, so such an entity has all its aggregates over no row
  (0 for counts and sums, NULL otherwise). It is excluded on both sides exactly
  when the conjunction of conditions fails at those empty values
  (`fails_empty`). Ranges, peaks and parent fields are never assumed empty.

Rewritings that are proven sound and applied:

- a row-level derived alias is replaced by its definition, recursively, so a
  summed conditional alias equals the inline conditional sum. Only a sum with a
  zero default is read as conditional;
- a per-entity first/last window becomes a term carrying its own aggregate and
  row predicate;
- a row filter before aggregation is conjoined into every aggregate it feeds. It
  changes both the qualifying and the reported populations, and it narrows the
  entity support. It distributes into `count_if` only where an entity left
  without rows cannot qualify: `≥ 2`, `> 0`, `= 3`, `≠ 0`, a strict comparison,
  or a conjunction with one such conjunct. It never distributes into `= 0`,
  `≤ 1`, `< 2`, `≠ 4` or a non-strict comparison of two counts;
- a child-row filter before a parent rollup keeps every parent, so it is
  equivalent to the same predicate inside the rollup aggregates, also for an
  absence;
- parent and entity grain agree only when the conditions exclude an entity
  without rows, there is no parent condition, and the report is not the parent
  amount.

Anything else has no normal form and is never proven. A plan proven equivalent
to no reading is refused as `scope` on every wire. A correct frame option
therefore stays available through the policy's merge whenever all earlier
options fail the proof. Without any reading to compare (the frame yields none),
the phase obligations above decide.

What the proof distinguishes, each with a mutation test in
`tests/test_span_proof.py`:

- operator, threshold and sign;
- count versus sum, and the amount's unit;
- grouping key;
- a dropped term;
- a term cross-assigned between two aggregates;
- the same event meeting two conditions versus two independent conditions;
- a bound on a sum versus a bound on each event;
- a modifier migrating between conjuncts;
- a location bound to the report versus to the threshold;
- a window count summed over detail rows versus the total of per-entity counts;
- a prefilter versus a conditional count under a zero-admitting condition or an
  upper bound;
- parent versus entity grain under an absence or an upper bound.

What it keeps equivalent:

- aliases, closed bounds and mirrored comparisons;
- prefilters under conditions that exclude an entity without rows;
- a row field totalled over the rows after a window versus the total of
  per-entity sums;
- `any` written as a count of at least 1;
- detail grain versus parent grain where no empty parent can qualify.

Limits:

- the normal form is syntactic within these rewritings. Two plans that are
  equivalent by other algebra (a negated bound, a disjunction split into two
  counts) are not proven, and are refused when a frame reading exists;
- the proof is only as complete as the frame's readings. A correct reading the
  frame does not derive is removed from an earlier choice when the frame reads the
  question.

So three layers differ:

- the **compiler** supports `days` and min/max anchors;
- an **inherited route** may use either, and its plans are guarded;
- the **frame** builds only per-entity first/last anchors with plain or inclusive
  order, and records a reason for offsets (`anchor-day-offset`) and for the
  parent's own day (`unsupported-field:parent-day`).

Limits: the anchor's event class (which status the first/last event has) is
bound by `synth_check._temporal` for span plans only. For inherited plans the
guard checks the anchor's kind (first, last, opening), not its predicate.

The `daily` and `comparison` rules close the two classes QA reported on the
synthesis path. The checker accepted a day-only grouping because a daily phrase
asked only for "day" in the grouping. A free "exceeded" or "count of A … count of
B" was bound to no operator, so a co-occurrence passed, and so did a filter
equating one status to two values.

## The shared semantic reader (`span_reader`; implemented)

**Why.** Two development failures had one cause. Replacing a clause connector by
another known verb made the frame raise a generic error, and the old weak rule
then passed wrong choices. A per-entity total plus a separate reported status
made the frame say `flat-clauses`, and an inherited composition passed with the
status moved, an unfiltered report, and even a grouping by place. In both, a frame
failure left no proof, and the fallback passed.

**One reading.** `span_reader.reading(question, release)` is built once and used by
composition, the scope verdict, the reference plans, `check`, the guard and the
audit. It holds the canonical text, the opt-in grounding (with day windows), the
frame or its refusal reason, whether the question qualifies a population, and the
effective roles:

| role | content |
|---|---|
| population | the qualified entity (leading, trailing or counted; a region scope after it) |
| clause | one condition: count, distinct count, total or row amount, parent amount, existence, absence, comparison (both sides) or parent region |
| report | the head: its unit, peak, difference, and the values and numbers written in it |

Each role keeps its token offsets and its original value (`pN`) and number (`nN`)
bindings. Nothing is deleted. A value or number that no role places, a temporal
clause, an unproven boundary or an unplaced population is a named gap.

**Qualified populations.** An entity with a clause opener inside its own clause
("stations with …", "batches at Amber with …", "orders in Basin that had …")
qualifies a population. The owner of an anchor ("after each station's first X")
does not. This is read on linked tokens too, so it holds where the frame, and
even grounding, do not read the question.

**Role proof** (`span_reader.obligations`). The proof is on the plan's normal form,
and nothing is re-run to judge the plan:

- **grain**: one row per entity or parent; under daily wording ("on the same
  day", "a day with …"), one row per entity and calendar day, read on its own as
  `entity-day`. Any other key (a place, a day alone) has no normal form and fails.
  A daily grouping where none is written, or none where one is, fails;
- **report**, verified independently of the conditions:
  - the asked unit: entities (after a daily grouping: the entities with a
    qualifying day, never the entity-days); rows; the sum of the asked field; the
    parent amount;
  - a peak exactly where the head asks one, and a difference exactly where it
    subtracts;
  - every value written in the head, shared ones included, as a conjunct of the
    reported aggregate with its written polarity. No qualification-only value
    may be inside it;
  - every number written in the head as a conjunct of the reported aggregate.
    Such a number never appears in any qualifying aggregate: a report-only
    threshold never limits which entities qualify, and a row filter before
    aggregation would put it into every aggregate;
- **clauses**: each clause is matched to one distinct condition:
  - its own operator and closed, signed number;
  - an aggregate of its own unit: a count, a sum of cents or units, a distinct
    count, or the parent amount;
  - existence is at least 1, absence is 0;
  - a total word forbids the per-row reading;
  - its predicate holds its own values as written: a conjunct, a negated
    conjunct ("not X", "outside X"), or a member of a written alternative;
  - it holds every number that bounds its counted events ("at least 2 Drift
    checks costing more than 100 cents" is one count of events meeting both),
    so a separate count of expensive events or a sum of charges fails;
  - it never holds a value or number written only in another clause or in the
    report. A value or per-event number written in every clause may be a row
    filter before aggregation;
  - a comparison, by "than" or by a verb ("A outnumbered B"), has its direction,
    strictness and one side per aggregate;
  - a time-ordered clause: the target's values and quantifier as above, the
    anchor's values inside the condition. An existence may also be stated as an
    extreme day of the target rows compared with the anchor. The relation itself
    (direction, strictness, endpoints, offsets, anchor kind) is the guard's exact
    `order` obligation, which every plan also meets; further bounds of the same
    day relation belong to that clause;
- **no extra condition**: every plan condition must have a clause;
- **regions**: a parent region (or "outside" it) is a parent condition, or
  restricts every aggregate, with its polarity.

Any gap proves nothing, so the plan is refused (`scope`, `role:<gap>`). Gaps
include:

- an unproven boundary;
- an unplaced value or number;
- a universal ("only");
- kept ties;
- a sequence or an unclear time bound;
- an absence over an anchor.

No specialist wording is exempt from the role proof.

**Where it decides.** Only where no reference reading can decide: the frame raised,
composed nothing, or yields no reference for a qualified question. Where the frame
yields references, equivalence to them decides exactly as before, so every earlier
proven case is kept. An earlier route's plan is kept whenever it shows all
obligations, by either proof.

**The parent's request day.** Composition does not read the parent's opening day.
For the roles only, the reader grounds the question once more with the opt-in
`opened` argument, so a qualified clause relative to that day ("work orders that
had a Cancelled operation after their request day") still has its target values
and quantifier proven. The day relation is the `order` obligation's, and the
normal form reads the parent's day (`("parent", "opened")`) and day differences as
per-entity values. An earlier exact route for such a question stays reachable.

## The bounded phrase parser (`span_parse`; implemented)

**Why.** An audit, a role checker and the frame each read the question their own
way, and they disagreed. The proof of an inherited plan was hand-written
ownership rules, while composition used the frame. A wrong prefilter could pass
one and fail the other. The parser makes one typed reading drive both sides.

**How it reads.** Over the reader's source-linked spans (population, clauses,
head), each span gets its compatible typed fragments:

- a qualifying clause becomes one closed program test of its kind (count,
  distinct count, total or per-event amount, parent amount, existence, absence,
  comparison by "than" or by a verb, parent region), with a time-ordered relation
  and its window where written;
- the head becomes one report (rows, a total of the asked field, entities, the
  parent amount, or a peak of one).

Each fragment keeps:

- the values with their written polarity and alternatives;
- each number's unit, comparator and sign;
- whether a number bounds each event or a total;
- the reported measure's own restrictions;
- the anchor's first/last event, comparator and window numbers.

A span whose wording allows two readings gets both (an amount without a total
word). A span with a material word that no fragment consumes gets none, and the
parse says why (`unread-cue:<word>`). Such words include:

- a first/last or temporal cue outside a time-ordered clause;
- a distinct cue without a distinct count;
- a grouping word outside a calendar-day grouping;
- two values of one kind joined by "and";
- a region inside a row;
- any cue outside every span.

**How it combines.** By grammatical role: grain (`entity`, or `entity+day` where the
wording groups by day), qualifying tests, report. The bounds are explicit:

- `MAX_ALTERNATIVES = 2` per span;
- `MAX_STATES = 64` combinations, more is refused as `too-many-states` before
  any check;
- `MAX_READINGS = 6` distinct meanings, more is `too-many-readings`.

Every complete combination is rendered as a program and passes the unchanged
pure checks and lowering (with the opt-in windows). Plans equal under the scope
normal form are one meaning.

**When it reads.** Only for a qualified question whose frame stopped on a generic
unexplained token or on a calendar-day grouping (`PARSED_AFTER`). Every other
frame refusal binds the parser too, so nothing the frame refuses for a reason is
guessed. Examples: an absence over an anchor, a sequence, an unclear time bound,
an ownership the shared check does not read, a day offset, ranking ties, a clause
boundary.

**One reading for generation and approval:**

- `span_compose.compose` offers the parser's readings, after the full verify
  chain and the guards, when the frame reads nothing;
- `span_scope.references` returns them, so the guard accepts an inherited plan
  only when it equals one of them under the normal form. The complete normalized
  predicate of every aggregate (shared terms, signs, units, negation), the
  retained population (support, childless parents at parent grain) and the
  report are compared exactly;
- `span_path.check` derives the same texts, so a written program is "rejected at
  frame" unless the shared reading states it;
- `audit` shows every span's fragments, the readings, and the checks that refused
  a combination (`parsed`).

The readings come from the question alone; a candidate never proves itself.

**What it replaced.** For every question the parser reads, the role proof's
hand-written ownership rules no longer decide; exact equality does. The role proof
remains only as the fallback where no typed reading can be stated in the program
language: a clause relative to the parent's own request day, or a gap. It is also
strengthened in the reverse leak direction: a qualifier's per-event number never
restricts the report.

## Polarity, quantified subject and report grain (implemented)

**Why.** Once one interpretation drives both composition and approval, an error in it is
approved by itself. Three code-review probes showed such errors:

- a negation of one place became an absence of the event;
- an existential amount ("any check over N") was also read as a total;
- a daily qualification narrowed the reported rows to the qualifying days.

**In the interpretation** (`span_reader`, carried into every frame-less fragment):

- **one owner per negation** (`_owners`): a negation written before a value's
  closed preposition or article ("not at Ridge") negates that value only, and is
  never also the clause's absence quantifier. "no", "without", "never", or a
  "not" before a verb remain absences;
- **the quantified subject** (`_per_event`): an existential article ("a", "an",
  "any", "some") whose subject is an event makes its amount a bound of that one
  event. An amount with no event subject and no total word keeps both readings
  (total or one row); an explicit total keeps the total;
- **source evidence per operator** (`Clause.evidence`): each quantifier, negation
  owner, per-event subject and number keeps its token position and word. The
  parser's fragments carry it into the audit.

**Independent invariants over the lowered steps** (`span_invariants`; guard names
`polarity`, `per-event`). They are read from the linked wording and the typed
plan's own filter steps, with their own rules, never from the shared
interpretation, and they are checked on every plan of every wire:

- **polarity**: a count or total condition that a group without matching rows
  passes (= 0, <= n, < n) needs a written absence or a number that admits zero.
  A value's own negation never licenses it;
- **per-event**: a number written for one event under an existential article is
  never compared with a sum of events (the number or the number closed by one).

They are necessary conditions only, and never make a plan acceptable alone.

**Two grains** (probe 3): a population qualified per entity and day whose report
counts every event of the qualifying entities needs a qualifying grain different
from the report's. The approved program language states one grain per program:
a qualifying group and a report over the same rows. A plan with an entity-day
window, then a per-entity maximum of it, then all rows, may be expressible in the
typed plan language, but no verified lowering produces it here. So it is an
explicit unsupported decision on every wire (`unsupported:two-grain-report`,
parser reason `two-grain-report`): no composition, every inherited plan and
written program blocked. Daily qualifications reported per entity (or per entity
and day) stay supported.

**The parent's own day, flat questions** (opt-in, `ground(..., opened=True)`):

- the frame reads "after / on or after / before / within N days after / between M
  and N days after their work order's request day" as a relation of each row
  with its own parent's opening day;
- the program form is `day>opened [within nN [to nN]]`; the checker binds it to
  its cue, strictness and window numbers; lowering emits the compiler's `days`
  difference at detail grain;
- a qualifying condition relative to the parent's day at parent grain is not
  lowered (the day is not a rollup row field). Those questions keep their earlier
  reason (`unsupported-field:parent-day`), and the role proof with the `order`
  obligation decides inherited plans.

## Cue ownership, both ways (implemented)

**Why.** A word somewhere in the sentence could authorize an unrelated expression:

- a consumed "not at Marsh" licensed an absence elsewhere;
- an absence over an expensive event was read as an amount;
- a daily word anywhere made a peak over days look like two grains.

**Ownership in the reading** (`span_reader`):

- each quantifier is owned by its own clause: an existential article, or an
  absence quantifier not consumed by a value's negation;
- each negation has one owner;
- each per-event number belongs to its own subject. "no Leak check costing more
  than N" is zero such events (`none(p and nN(cents))`); "a/any Leak check …" is
  one such event; a total word keeps the total; a negated total ("no total
  above N") is refused, never dropped;
- a clause holding two plain values of one kind (one event with two statuses) is
  unread, which triggers the bounded alternative splits (below);
- the target's own named extreme ("their latest X was …") is recorded as such.

**Ownership in the independent invariants** (`span_invariants`), read from the
linked wording and the plan's own steps:

- **polarity**: every zero-admitting condition is matched one to one with an
  absence quantifier written over its own event phrase, whose values all
  restrict that condition's aggregate (row filters before it included). "No X"
  stated as "some X", or an absence where none is written, fails. A value's
  negation is consumed and licenses nothing. A zero wording the phrase reader
  does not place ("none", "zero", "at most", "exclude …") leaves this invariant
  without a claim;
- **per-event**: under an existential article or an absence quantifier, a
  number written for one event is never compared with a sum;
- **peak rows**: in a peak over groups (days, places), every written value
  restricts the rows each group counts. No condition between the grouping and
  the peak selects groups, unless the wording qualifies them ("days with …").
  The largest count of all rows on the days having one requested event is
  refused; a conditional count per day, or a row filter first, passes.

**Two grains, proven.** The rule now needs a qualified population, with a
qualifying clause holding the daily wording and a head that does not group by
day. A peak over calendar days with no population has one grain and is
supported again.

**Extremes of the target, in the guard and the role proof.** Against the
parent's day or another anchor, an extreme of the target's rows stands for "some
row" only where it is exact:

- with no upper end in the cue's direction: the latest day after, the earliest
  day before;
- never for a bounded window (+2 and +7 defeat the latest for "within 5 days
  after"; 0 and +2 defeat the earliest);
- where the wording names the target's extreme ("their latest X"), that extreme
  and only it, and a count of rows is then refused.

This holds in `span_guard._fits` (via `Cue.target`) and in the role proof.

**Bounded alternative splits** (`span_reader._alternative_splits`). When the
committed split leaves a clause unread, at most `MAX_SPLITS = 8` other splits are
tried: one more cut at a joiner, finite verb or connective verb after a noun
phrase ("… also recorded a Leak check"), or two adjacent clauses merged. Exactly
one complete alternative is used. Two complete alternatives are a
`split-ambiguous` gap, and none keeps the first failure. The parser then reads
the alternative like any other split, so composition and approval agree.

**Gap reader.** A run that is only a regular inflection of a closed operator cue
or neutral connective is a grammatical fragment, not a missing business fact.
The question still does not ground, so nothing is answered from it.

## Lexical front end (`span_normal`; implemented)

**What it does.** Before the span path grounds its own reading, closed English
constructions whose meaning grammar alone fixes are rewritten into forms the
grounding already reads. Each rewrite is an `Edit`:

- the character range of the original question it replaces, and the source text;
- the replacement text and its role;
- its binding (`"ge 2 over 'Drift check'"`) and the justification.

Nothing is guessed: no domain synonym is added, and no unknown word is removed or
made neutral. A construction the stage does not prove is left exactly as written,
with a named reason in `Normal.refused`. Audit shows both (`normal`).

**Implemented roles.** Every rewrite is one occurrence; rewrites never overlap
(a later one over the same characters is refused as `overlapping-rewrite`).

1. **`count`: a count of one event phrase with an explicit comparator.**

   | written | normalized |
   |---|---|
   | a Drift check at least twice | at least 2 Drift check |
   | Drift checks at least twice (no article) | at least 2 Drift checks |
   | Drift at least twice (a released status alone) | at least 2 Drift check |
   | a Signal loss check on more than one occasion | more than 1 Signal loss check |
   | a Renewed loan on two or more occasions | at least 2 Renewed loan |
   | a Leak check at Ridge two or more times | at least 2 Leak check at Ridge |
   | a Paused operation at most once | at most 1 Paused operation |

   - **Counts:** once, twice, thrice; "N times" (singular "1 time" only); "N or
     more / fewer / less times"; "on N occasions" with the comparator before the
     number or after it (singular "occasion" only for one).
   - **Comparators:** at least, at most, no / not more than, no / not fewer
     than, no / not less than, more than, fewer than, less than, exactly; or
     more, or fewer, or less after the number. Exact and lower or upper bounds
     stay distinct. One count with two comparators is refused.
   - **The counted phrase**, read with the release's own linker:
     - the phrase introduced by "a"/"an" right before the count, which must link
       to exactly one event noun, with no entity, number or operator cue;
     - otherwise, the longest run right before the count made only of released
       values, the event noun, and "at"/"in"/"from" before a place. It must hold
       exactly one event noun, or exactly one released status. A status is the
       status of one event, so the release's own event noun (the last word of its
       item label) is written after it. A multiword value is one unit: "Signal loss
       checks" is never split into "loss checks".
     - The word before the phrase may not be an operator cue, a determiner, an
       article left behind, "and"/"but", or a number. "No Drift checks more than
       once", "Drift or Leak checks at least twice" and "a Leak check and Drift
       checks at least twice" (does the count cover both?) stay as written.
2. **`quantifier`:** "multiple" right before an event phrase (as above, with one
   event noun) is "at least 2".
3. **`comparator`:** "not more than N" is "at most N"; "not fewer than N" and
   "not less than N" are "at least N". The negated strict bound is the
   complementary closed bound, so zero stays admitted exactly where it was.
4. **`field-label`:** the release's own day field (`check_day`, `treatment_day`,
   `loan_day`) written with its other day word ("check dates", "check days",
   "treatment date") is that day field. It is never rewritten after a value, the
   event noun or a number: "the Drift check date" is the date of a Drift check
   and stays as written (`field-label-qualified`). The label "check day" itself
   is already read by the linker.
5. **`possessive`:** a plural possessive mark ("stations' checks") names the
   same noun. Grounding already drops it; the guard's own tokens now see the
   same text, so such a question is no longer "unreadable" there.

The forms come only from the checked release: its labels, its statuses and its
day field. No domain synonym, no example text and no question wording is used.

**Refused, left as written:**

- `bare-multiplier`: "a Drift check twice", "on two occasions" (exact or at least?);
- `two-comparators`;
- `multiplier-of-amount`: "twice the adjustment", "three times as much";
- `occasions-qualified`: "on two separate occasions" ("separate" may mean days);
- `phrase-led-by-operator`, `quantifier-led-by-operator`,
  `quantifier-without-event`, `field-label-qualified`;
- `no-event-phrase`, `phrase-unlinked`, `phrase-not-one-event`,
  `phrase-with-entity-or-number`, `phrase-with-cue`.

An unknown noun inside the phrase ("by a technician") is never erased. The
question keeps that word, and nothing is answered from it.

**How it is carried through.** One normalized text drives everything:

- the shared reading (`span_reader.reading`), so the frame, the parser, the
  scope proof and the role proof read it;
- the guard (`span_guard.violations`): every wording obligation and invariant
  reads the normalized text;
- composition and `check`, through `synth_check.verify(..., wording=...)`. The
  wording obligation reads the normal form, while admission still reads the
  question itself.

The question itself keeps controlling identity, the request body, hazards, user
scope and admission.

One earlier outcome is reconsidered: an earlier reader's "held" whose every named
missing fact lies inside a proven rewrite, with nothing named on the normalized
wording, is not a real gap (`span_path._explained`). Every other hold, every
hazard and every named fact keeps its earlier outcome.

**Tests** (`tests/test_span_normal.py`). Public acceptance in the three fixture
domains and in a novel library-lending event release built in the test. Every
supported count must:

- be rewritten with its source range and binding;
- compose;
- reach a public option, and every option it reaches must give the right number
  on rows built to separate exact from lower bounds;
- have its wrong bounds blocked.

Refusals and untouched questions are tested too, and the established grounding
still refuses the unread word.

`tests/test_span_reach.py` adds public reach for several phrasings of one count
in two domains, the weather fixture and the novel lending release:

- no article, a status alone, occasions, "two or more times", "multiple",
  "not fewer than", "more than once";
- every phrasing must be rewritten, reach a public option, and give the right
  number; wrong bounds are blocked;
- day field labels reach the daily choices in three domains;
- the negative controls above stay as written with their reasons;
- the defaults still refuse every new form.

**What the front end does not do** (each is left as written):

- verb forms of the event noun ("stations checked for Drift");
- word order other than a phrase before its count ("at least twice a Drift
  check");
- vague quantities ("several", "repeatedly", "a few");
- ordinals ("a second Drift check");
- any synonym of a released label, and any spelling variant of a field label
  other than its own day word.

The linker already reads regular plurals, verb forms of states, the possessive
"'s", hyphenated labels and each label's last word; nothing is duplicated here.

**Not measured here:** how much of the development set these forms reach. That
needs a QA run.

## Universal days and separate peak grains (implemented; revised)

Both are plan-independent refusals in `span_guard.violations`. They are read on
the question's lexical form and on the text the reading uses (the chart's
restatement, when the chart reads the question), so neither text can hide them.
They are checked before any other obligation, so a read error elsewhere cannot
mask them.

- **One population reading** (`span_invariants.counts_entities`, `population`).
  The daily guard (`span_guard.asks_entities` now delegates), the universal-day
  invariant and the peak invariants share one entity-count reading:
  - "how many / number of / count of" followed by the entity;
  - a bare imperative "Count stations …" and "count the number of …";
  - a qualified population: the entity followed in its clause by a relative
    word, "with", any of the frame's own finite openers ("recorded", "had", …),
    or a participle ("recording", "having"; prepositions ending in -ing
    excluded).
- **Universal days** (`universal_days`). In a question about entities, a day
  quantifier ("every / each / all / per … day", "every calendar day", "on all
  days", "each of the days", "daily") anywhere in the sentence of a condition
  constrains that condition. This holds on either side of a comma or semicolon:
  "a Drift check more than once, every day" and "two or more Drift checks, every
  calendar day" are universal.

  The existential plan is wrong there (on two observed days it counts a station
  with two checks on only one of them), and no program form proves a whole day
  domain. So the question is `unsupported:universal-days` on every wire: span
  options, inherited and built choices, decided replies, and a written program
  through `span_path.check`. The parser and the chart stop on it too.

  Not universal:
  - a sentence-initial framing followed by a comma ("For each day, how many …"),
    which is a per-day report;
  - a question about events ("How many Drift checks were recorded each day?");
  - a delay ("each day after …");
  - "on the same day" and "on any one day", which keep the existential reading
    and still reach their choices.
- **Separate peak grains** (`separate_grain`, `report_units`). Every place, day,
  region or entity noun outside a qualifier is a reporting unit the plan must
  account for, whatever introduces it: "by network", "by any network", "in a
  network", "for a network", "at a network", "per network", "on the same day".
  No list of key words decides it. These are not reporting units:
  - a qualified population entity, and every unit inside its qualifier. The
    qualifier runs to punctuation, or to the head of the question when no
    punctuation is written ("… with a Drift check what is the highest …");
  - a day after a number ("within 3 days") or an ordinal, or before a temporal
    relation;
  - a place noun after one of its own values ("the Ridge network").

  A qualified peak with any reporting unit other than the entity regroups the
  qualifying rows. That includes "by one station on the same day", whose
  qualification and report have different grains. No program form states it, so
  the question is `unsupported:separate-grain` on every wire. The per-station
  control ("recorded by a single station") and a unit owned by the qualifier
  ("stations with a Drift check in any network, … by a single station") keep the
  population's grain.

  For an unqualified peak, the reporting units are its exact keys (`peak-rows`):
  missing, extra and crossed keys and wrong signs are refused on every key
  subset, now including units written without a key word ("by network").

## Typed chart route (`span_chart`; implemented)

**Why.** Every other span reader starts from the synthesis grounding and inherits
what it omits. A question the grounder refuses composes nothing, for example a
state named as a countable noun with no event noun: "exactly two Drifts", "no
Leaks". So does a question whose frame and parser read nothing, or whose every
reading is rejected. The chart starts from the question's own tokens instead.

**Lexemes.** The original tokens are matched against a lexicon derived only from
the checked release, longest phrase first. Each lexeme keeps its exact character
range:
- the release linker's own vocabulary (`semantic_terms._lexicon`): entity and
  event labels and last words with plurals, state labels with their verb and
  plural forms, places, the place and amount fields, and the day field;
- nominal state forms (`relation_terms._nouns`);
- the day field with its other day word.

A phrase with two release roles, a release form that is also a closed grammar
word, or a release term the chart does not lower (a note, a flag, the units field,
a parent region or day) stops the chart. Hyphens and possessive marks are covered
as such; any other mark stops it.

**Constituents.** A closed grammar covers every lexeme with a typed constituent:
- **heads:** an entity count ("how many / count / what is the number of"), an
  event count, or a peak ("what is the highest number of …");
- **predicates**, each with its own quantity and polarity:
  - quantities: "a", "any", "no", "zero", "multiple", a comparator and number
    ("exactly two", "more than one", "two or more", "no more than 3"), a bare
    plural (existence), or a multiplier after the phrase ("at least twice", "on
    two or more occasions");
  - the event reference: a state with or without the event noun. A state is the
    status of one event, so a countable state mention refers to its events with
    the event noun implicit; it must name exactly one release value;
  - a place ("at Ridge") and a per-event amount ("costing more than 100 cents").
    A per-entity total is never read here;
  - polarity: "never", "did not", "without" and "no" negate their own predicate
    only. A negated bound is its complement, and a negated exact count is
    refused;
  - connectors: relatives, "with", participles, finite verbs, "and", "but" and
    commas;
- **an existential day modifier** at the end of the predicate list ("on the same
  day", "on a single day", "on any one day", "on at least one day"). A universal
  one is refused;
- **peak grains**: "on the same day", "per day", "each day", "by one / a single /
  any / a <entity or place>", and "in one <place>", up to two.

The chart stops on any unconsumed word (nothing unresolved is dropped), and on
each named ambiguity:
- a bare number ("two Drifts": exact or at least?) or a bare multiplier;
- pooled values ("Drift or Leak checks");
- a multiplier in a coordinated list ("a Leak check and Drift checks at least
  twice");
- an absence on one day, a place together with an amount, or a lowest peak;
- any head other than the three above, which includes every qualified peak.

**Typed obligations and lowering.** The reading is a typed structure. Each
predicate has its row atoms (state, place, per-event amount) and the closed
interval of matching events per group. The structure also fixes the grain
(entity; entity and day; or the peak's keys) and the report. It is written twice,
from the same types:
- **program texts** of the existing program language. Value and number
  references are numbered in the restatement's reading order, as grounding does;
- **a restatement** in plain forms the existing reader reads. Absences come
  first; a conjunction does not depend on its order.

`span_normal.normalize` returns the restatement (`Normal.chart`) only where the
chart is active, with one evidence edit per typed constituent; the edits partition
the question. That text is then what the grounding, the frame, the parser, the
checks and every guard read. Identity, the request body, hazards, named gaps,
authorization, attempts and admission keep the original question.

**When it is active** (`span_chart.active`). All of the following must hold:
- the chart reads the whole question;
- its restatement differs from the lexical form;
- the span path does not compose the lexical form (`legacy_reads`: no options,
  and no binding or `unsupported:` refusal named on any candidate).

**Shared state (revised: deterministic under concurrency and in any order).**
The previous revision published a provisional None while a decision ran. A
concurrent caller then saw a lexical reading (missing or skip only), and an early
`legacy_reads` probe could leave that None behind for good. Now:
- **Completed results only.** Readings and decisions are kept in bounded maps of
  immutable results (`span_chart._Results`). Each has one short lock for get,
  put and oldest-first eviction, and no computation ever runs under it. The
  first result published for a key wins; a concurrent duplicate is identical
  because every computation is deterministic. A failed decision (an `_ERRORS`
  exception) is not published.
- **Context-local recursion guard.** While a decision runs, only the deciding
  context reads the question as its lexical form. `span_chart.deciding` keeps a
  context variable of (key, thread) pairs, set on entry and always reset on the
  way out, exceptions included. Every other thread and every later call computes
  or reads the completed result.
- **No global serialization.** Unrelated questions never wait for each other, and
  a reentrant call never waits on a lock. Keys are the question and the checked
  release's full contents, so releases never share a decision.

Tested in `tests/test_span_chart_state.py`, from a fresh state each time
(`span_chart.clear`): a decision held open in one thread while another requests;
four concurrent first requests released by a barrier; a legacy probe before the
first request; an exception inside a decision; probe order across two releases;
the bound and first-result rule; and public admission afterwards.

**Cross-check** (`span_compose._charted`). Each chart program goes through:
1. the unchanged opt-in chain on the restatement's grounding (`verify`: syntax,
   meanings, unit, wording, lower, compile, consistency, output, screen,
   obligation, and admission of the question itself);
2. `span_chart.met`: the plan must state exactly the structure's obligations,
   read from its own steps independently of every reader. That covers the keys
   and report, and per predicate the atoms and integer interval (with `gt n` ≡
   `ge n+1`). A row filter before grouping is accepted only when no predicate
   admits zero, and at parent grain only parent-grain plans meet an absence;
3. every guard.

When the reader also composes from the restatement, only plans both produce are
offered; if they share none, nothing is offered (`chart:disagree`).
`span_path.check` applies `met` and counts chart programs as derived. An earlier
held outcome whose named words lie in chart constituents (or which named none
because an earlier reader failed) is reopened (`_explained`); hazards never are.

**What this reaches that was impossible before** (`tests/test_span_chart.py`,
public numerical tests in the weather and textile fixtures and in a novel
deliveries release built in the test):
- countable states with exact counts ("exactly two Drifts / Rinses / Delays");
- several predicates with independent quantities and negation ("more than one
  Drift and no Leaks", "at least two Breakdowns but never had a Refusal", "did
  not record any Refusal had two or more Breakdowns", "with multiple Tints and
  without any Fixes");
- a per-event amount versus a per-entity total;
- the existential day count ("multiple Drift checks on at least one day");
- peaks over a day with a countable state.

Legacy behaviour is asserted where it shows the gap (the span and synthesis
groundings both refuse the nominal forms). Wrong bounds, dropped absences,
absences read as existence, totals and cross-day counts are blocked, and `met`
is tested against grain, report, atom, interval and prefilter mutations.

**Scope of every predicate (revised).**
- **Polarity.** A connector ("with", a verb, "without", "never", "did not") sets
  the polarity of its own predicate only. A predicate after "but" with no
  connector of its own is the contrast and is positive ("without a Drift but at
  least one Leak", "did not record a Drift but a Leak"), with its own explicit
  bound. A negative carried by "and" or a comma into a predicate with no
  connector ("without a Drift and a Leak": neither, or not both?) is refused
  (`negation-scope`). "neither … nor" and "or" between predicates are not read.
- **Polarity checked on the original spans.** The guard also runs the polarity
  invariant on the question's lexical wording. There it places an absence over a
  countable state with no event noun (`zero_without_absence(..., nominal=True)`;
  off by default). A plan whose absences outnumber the written ones is refused
  even when the restatement and the compiled plan share the mistake.
- **Grain.** Each predicate records its clause, one per connector. A one-day
  modifier belongs to the clause before it. When another clause has its own
  conditions ("stations with exactly two Drifts had at least three Leaks in a
  day"), the grains differ, and no program form states one condition per grain
  in one qualification. So the chart refuses (`independent-day-grain`), and the
  guard refuses on every wire (`unsupported:day-grain`, from
  `span_invariants.mixed_day_grain`, read on both texts; the parser stops too).
  - The guard cuts clauses at the population's openers, up to its head or the
    end of its sentence. "with" or a relative word right after an event noun
    modifies that event and does not open a clause.
  - Kept: a single coordinated clause before the day phrase ("at least two Drifts
    and a Leak on the same day": a shared day), and an all-time qualification
    with no day phrase.

**Reports over a qualified population (new).** A count or a signed total of the
qualifying entities' own events:
- "For stations with exactly two Drifts, how many Leaks were recorded?"
- "How many Leaks were recorded by stations with at least two Drifts?"
- "What is the total adjustment of Leaks for stations with at least two Drifts?"

The qualifier's predicates bound per-entity counts. The report's own row
predicate (state, place, per-event amount) restricts only the reported
aggregate, and a qualifier value never restricts it.
- **Restatements:** the plain forms the reader already reads. Counts take the
  "were recorded by <entities> that had …" form; totals take the "For <entities>
  with …, what is the total <amount> of …" form.
- **Programs:** `group entity; qualify …; report rows(R)` or `report sum(cents,R)`.
- **`met`** requires one per-entity grouping, the qualifier's exact intervals,
  and a result that totals one aggregate with exactly the report's atoms: a
  count, or a signed `sum(cents)` / `sum(if(P, cents, 0))`. No row filter may
  precede the grouping, since it would restrict the qualification too.
- **Refused:** a daily qualifier with a report (`two-grain`), a per-day report
  list, and parent releases (`parent-report`).

**Whole-population peaks of a signed total (new).** "What is the highest total
adjustment recorded on a single day?" becomes `group day; report max(sum(cents))`,
with `met` requiring an unfiltered `sum(cents)` per group. With a row condition
("the highest total adjustment of Leaks on a single day") it is refused
(`signed-peak-scope`): whether a day without such events has no total or a zero
total changes the maximum of signed totals, and the wording does not say.

Tested in `tests/test_span_chart_scope.py` with public numerical tests and
mutation refusals:
- contrasts with the shared two-absence mistake;
- the mixed-grain variants with their same-day and all-time controls;
- count and signed-total reports in the weather, textile and deliveries
  releases;
- signed daily peaks in two releases;
- the default-off nominal polarity reading.

**Remaining** (each refused, never approximated):
- qualified peaks and every separate grain;
- one condition per grain in one qualification (the mixed-grain family);
- a count of days ("on how many days …"), per-day lists and per-group reports;
- totals of the units field, averages and other measures; differences of totals;
- a peak of a total with a row condition;
- reports at parent grain, regions and parent amounts;
- temporal order and comparisons of two counts in the chart;
- a place together with an amount, and two values of one kind;
- lowest peaks, "neither … nor", and "or" between predicates;
- word orders outside the grammar.

The chart's restatement depends on the reader reading its plain forms: if it
does not, nothing is offered. How much of the development set this reaches is
not measured here.

## Negative scope, peak eligibility, whole population, quantity totals (implemented)

**Negative scope** (`span_invariants._negation_scopes`). A negative operator keeps
its whole scope in the typed reading:
- **operators:** "never", an unowned "not", "without", "no" and "zero";
- **not operators:** a negation of one value ("not at Marsh") and a written bound
  ("no more than 3");
- **scope:** to a contrast ("but", "however", "yet") or the end of the sentence.

Two scopes cannot be represented, and each is refused on every wire (span
options, inherited and built choices, decided replies, written programs through
`check`; the parser stops too):
- **`unsupported:negated-day`** (`negated_daily`): the scope contains a one-day
  phrase. "Never recorded fewer than two Drifts in a single day" means no day may
  have fewer than two, a universal over the station's days. A day with at least
  two, the complement inside one day, is another question. The chart keeps
  `Pred.negated` and refuses a day modifier over a negated predicate
  (`negated-day`). One form is kept (`_anchored_absence`): a counted absence
  ("no", "zero") joined by "and" to an earlier positive event that no negative
  operator reaches, where every day phrase in its scope is "the same day".
  "Recorded a Passed check at Ridge and no Drift check on the same day" names
  the day of the Passed check: one day group with `any()` and `none()`. The
  same absence under "never" or "did not", with no earlier positive event, or
  with a day of its own ("on any one day", "in a single day") is declined.
- **`unsupported:negated-conjunction`** (`negated_conjunction`): the scope
  contains "both". "Never recorded both a Drift check and a Leak check (on the
  same day)" is an alternative of absences, not a conjunction of them, and no
  qualification here states it.

Kept: independent exclusions that write their own negations ("no Drift check and
no Leak check"), contrasts ("never … but recorded …"), positive conjunctions, the
positive daily reading, and plain non-daily negatives.

**Day eligibility of signed peaks.** A maximum of signed totals depends on which
groups it ranges over.
- **`unsupported:signed-peak-scope`** (`signed_peak_scope`, plan-independent): a
  peak of a total of the amount field with a row condition on the summed rows and
  no written group condition. "The highest total adjustment of Drift checks on any
  one day" may range over the days with a Drift check (rows filtered first) or
  over every day, a day without one counting zero; with negative totals the two
  differ. Refused on every wire, prior synthesis included.
- **`peak-eligibility`** (`signed_peak_broken`, per plan). The plan's groups are
  read from its own steps: a row filter before grouping makes "a row with those
  atoms", and each filter between the grouping and the peak is a bound on a count.
  They must equal the wording's groups:
  - no condition: every group. "Every group has a row", such as `count >= 1`, is
    no condition;
  - or the written condition ("on a day with at least one check at Ridge"),
    parsed as one count interval over released atoms.

  So `count(all) >= 1` before `max(sum(if(Ridge, cents, 0)))` is refused, and
  filtering by Ridge or counting Ridge checks are kept.
- **Not covered:** qualified-population peaks keep their own proofs. Totals of the
  unsigned quantity field are exempt: a zero total never exceeds a matching one.

**Whole-population modifiers** (`span_normal._whole_population`, lexical role
`whole-population`; the chart reads the same closed form in `_Parser.whole`).
- **Form:** across / over / throughout / among / from / for / in, then "all" or
  "every", an optional "of the" and scope adjective ("visible", "permitted"), then
  the release's own entity or place noun, and an optional "combined", "together"
  or "altogether".
- **Reading:** the release scope is the population every calculation ranges over,
  so the modifier names no grouping key and restricts nothing. It is removed with
  its source range; the chart records it as `Chart.wholes`. A peak's keys then
  differ: "across all networks" is no key, "by one network" is a key.
- **Never read:** another determiner ("by any network" is a key, "in each network"
  a grouping); a following qualifier, participle or release term ("across all
  stations with a Drift check" is a population); a value ("across all Ridge
  networks"); and the day ("every day" stays a universal condition).
- **Tested:** public counts, daily peaks and reports over qualifying entities, in
  the weather fixture and a novel orchard release.

**Totals of the unsigned quantity field** (chart measure `units`, typed evidence
`Chart.field`; the release's own label, e.g. "reading count", "crate count"):
- **reports over qualifying entities:** "What is the total reading count of Leaks
  for stations with at least two Drifts?" becomes `report sum(units,R)`;
- **peaks**, with or without a row condition: `group K; report max(sum(units[,R]))`.

`met` requires `sum(units)` or `sum(if(P, units, 0))` with exactly the report's
atoms, so the amount field or every event's quantity is refused. `span_eval.row`
gained a default-zero `units` field.

**Remaining, each refused rather than approximated:**
- universals over day domains, written or by negation;
- negated conjunctions;
- signed peaks whose group condition is not written;
- group conditions outside the closed count form;
- whole-population modifiers over days;
- averages and other measures of the quantity field.

## Peak keys and day sets of every clause (implemented)

- **Peak keys** (`span_invariants._grouping_keys`, now `report_keys`). A peak
  over groups binds exactly the reporting units the wording names ("on the same
  day", "on any one day", "by one batch", "per station", "by network", in any
  combination; see "Universal days and separate peak grains"). Signed row
  predicates are checked on every group configuration, entity included. An entity
  named as a qualified population ("among stations that …") is no grouping key;
  for such a peak only the keys are bound here, and the exact reading proves the
  rest.
- **Day sets of every clause** (`span_reader.day_sets_differ`). Under a daily
  grouping, a qualifying clause on another day set ("a Leak check on other days",
  "on a different day") or ordered against those days ("after that day") is an
  explicit unsupported decision on every wire (`unsupported:day-sets`). A clause
  on the same day, or with no day of its own, shares the grouping.

## Evidence-based clause boundaries, signed membership, coverage, day sets (implemented)

**One event per clause** (`span_reader._clause`). A clause quantifies one event
phrase. Two event nouns before any time cue are two subjects ("at least 3 Drift
checks also recorded a check at Ridge"), so the committed split is eliminated.
The bounded alternative splits then give the new verb its own subject: the second
clause is an existence of a check at Ridge, not a place restriction on the
counted Drift checks. A single event with a place ("at least 3 Drift checks at
Ridge") is still one clause. Together with the one-kind rule (one event cannot
have two statuses), this eliminates readings inconsistent with the event
evidence before anything is rendered.

**Signed membership** (`span_invariants._signed`). Membership is a conjunct of
the aggregate's own row predicate (count_if(P), or sum/min/max of if(P, …)) or of
a row filter before it, with the written sign:

- a value is a conjunct of its own; a negated value is a negated conjunct;
- an alternative is a member of an "or" conjunct;
- a value found only under another negation, inside another expression, or in
  the aggregate's field is not described.

The peak-row and absence ownership checks use it, so a daily count of the
complement (`count_if(not Leak)`) never stands for a count of Leak checks.

**Parent coverage restated** (`span_invariants.coverage_positions`).
"…, including orders with no operations at all" is the released reader's own
coverage clause: grounding removes it as a whole and keeps parents without
children. The same closed rule (inclusion lead, closed words, an absence over
the event noun) is read in the invariants:

- the clause states no second absence, so it never requires a second zero
  aggregate;
- a plan that would lose those parents (detail grain) breaks the new `coverage`
  obligation;
- a second absence written as a real predicate ("and no Cancelled operation")
  is still a second absence.

**Day sets of a report** (`span_reader.two_grain`). A day in the head shares the
qualifying grain only when it refers back to the qualifying days ("on those same
days", "on these days"). "On other days", "on any day" or a bare "on days" is
another day set. No released form states it with a daily qualification, so it is
refused on every wire (`unsupported:two-grain-report`).

## Occurrence verbs, restated existentials, coordinated populations, refusal-only requests, empty names (implemented)

**Verbs of occurrence** (`span_normal.OCCURRENCE_*`, lexical role `occurrence`; chart `_Parser.verb`, `_Parser.event_verb`; `span_gaps.fact`).

- **Class.** A closed class of verbs that only link an entity to its events, or an event to where it took place. Transitive: held / hold / holds / holding, ran / run / runs / running, organized (organised), conducted, staged, hosted, performed, and "carried out" in every tense. Intransitive, only after their events: occurred, happened and "took place" in every tense. A verb with a fact of its own ("cancelled", "rescheduled", "failed") is not in the class, and a release term (a status "Held") is read as that term.
- **Lexical form.** In a connector position the verb is the matching form of "record": after the entity, an event, a value, a relative word, an auxiliary or a negation, and before what a condition or a place starts with (an article, a quantifier, a comparator, a number, a value, the event noun, or "at" / "by" / "in" / "on" / "from" / "during"). Passive and participle forms after an event or "were" are "recorded", "-ing" forms "recording", "did not hold" "did not record". Forms the grounding already reads as closed vocabulary ("hosted", "performed", "occurred", "took place", "carried out") stay as written. "held back", "a run", "on hold" are not connector positions.
- **Chart.** The same class is a connector wherever "recorded", "had" or "logged" are: after the entity (transitive forms and "carried out"), and after an event reference (participles and the intransitive forms).
- **Missing facts.** A run is never offered when every word is a closed function word, a verb of occurrence, "including", or a sign word ("negative", "positive") in a question that names a released amount. The earlier wire's names pass the same filter (`span_path._names`). A noun naming an unreleased fact ("capacity", "scheduled start time", "rejection reason") and a verb with a fact of its own are still offered.

**"At least once" after a one-day phrase** (lexical role `restated-existential`; chart `_population`). "at least once", "at least one time" and "on at least one occasion" right after an existential one-day phrase ("on the same day", "on a single day", "on any one day", "on at least one day", "in one day") restate that such a day exists, and are removed. Read only after the population's entity, with no peak word before it, and at the end of its clause. "at least twice", "more than once", "every time" and the same words after a peak's day stay as written. A negation keeps its scope: "never … on the same day at least once" is still `unsupported:negated-day`.

**Coordinated whole populations and the measure's own day and total words** (`span_normal.whole_list`, `_measure_totals`; chart `_Parser.whole`, `_Parser._units`, the peak branch of `_parse`).

- **Lists.** After "across / over / throughout / among / from / for / in" and "all" or "every", a list of distinct released unit nouns (the item, the area noun, the entity) in any order, joined by commas and "and", each optionally after "all" again, with an optional final "combined", "together" or "altogether", is one whole-population modifier. It names no grouping key and restricts nothing. The event noun is read only inside such a list, and not right after a value or an event ("Drift across all checks and networks" may own it as a condition). A value, another release term, a determiner or grouping word ("each", "per", "by", "any", "one"), a noun the release does not hold, a repeated unit, or a trailing qualifier keeps the whole modifier as written.
- **"single-day".** Right after a peak word and before the release's amount or quantity label, "single-day" is the peak's one-day grain (written once: a second day grain is refused).
- **Total words.** "summed", "added up" and "in total" right after the measure restate a total ("total" before it). A measure with no total word is not read as a total ("the highest single-day reading count" stays refused). Not before "of" (the counted events follow the measure).

**Refusal-only requests** (`span_guard.refusals`, `span_path._plan`). `refusals` returns every plan-independent `unsupported:*` obligation of a question: universal days, separate grain, day grain, negated day, negated conjunction, signed peak scope, a binding frame refusal, a two-grain report and different day sets. These are the refusals `violations` names first for any plan, from the same code. When one holds (and the earlier outcome is neither a hazard nor a held gap), the request offers only the skip, plus the missing branch only when `_names` lists a possible fact. A written plan is then outside the grammar (invalid, attempted), and `check` still rejects it at the guard.

**Exact choices for plain counts, and no empty missing name** (`span_path._plan`, `_named_only`, `_without_empty`).

- The earlier compose wire's single checked frame plan is reviewed by report and roles (`frame_path`). When the span path composes exactly that plan (the same identity: question, release and typed plan) and nothing else, the bounded choice of that plan is offered instead. The guard is the same and the plan is the same, so no guard is weakened; a different span plan never replaces the earlier one.
- An empty missing name is never an offer. On every reused earlier request it is removed from each missing enum (a branch left empty is dropped), a free missing name must have a character, the skip is offered in its place, and the instruction `{"missing":""}` names the skip. A blank missing reply is invalid; the skip decides as the empty name did (blocked, not attempted). Every other branch and its decision are unchanged.

**Tests** (`tests/test_span_occurrence.py`): public numerical tests in the weather fixture and a novel tea-house release built in the test, with the wrong readings evaluated to another number and refused; source ranges of every new edit; the forms left as written; the missing-fact filter in both directions; refusal-only requests with written plans, skips and `check`; exact choices for plain counts; empty names on earlier review and missing wires. The synthesis helpers are unchanged, so the default grounding still refuses every new form.

**What works:** "held / ran / conducted / did not hold …" counts, absences, comparisons of two counts and qualified totals; "on the same day at least once"; coordinated whole-population lists on counts and daily peaks; "single-day" and "summed / added up / in total" on peaks of the quantity and of the unfiltered signed amount; skip-only requests for every plan-independent refusal; choices instead of field reviews for plain counts.

**What remains** (each refused or kept on its earlier wire, never approximated):

- intransitive verbs after an entity ("stations that occurred …"), phrasal verbs, and verbs of occurrence outside the listed forms;
- a list containing a value ("across all Ridge networks and weather stations") keeps the earlier wire, whose options are guarded but not read by this modifier;
- "single-day" before "number of" or a measure followed by "of" its events;
- a frame review whose plan differs from the span path's plan keeps the review form (report and roles), with the skip in place of the empty name;
- "including negative amounts" and other sign modifiers are only kept out of the missing facts; no calculation reads them.

## Question frames, detached clauses, restatements, noun-phrase gaps, whole-population words (implemented)

**Two lexical passes** (`span_normal.lexical`, `_merged`). The first pass reads the frame of the question and its restatements on the question itself: `span_fronted.frames`, `span_fronted.detached`, `span_fronted.totals` and `span_restate.restatements`. The second pass is the established set of roles, read on the text of the first. An edit of the second pass that overlaps an edit of the first is merged with it into one edit of the question (role `question-frame+count`, the union of both source ranges, the final text of that range), so every edit is still a source range of the question and the edits still splice into the normal form; a failure of that check raises and the question keeps its own wording. With nothing to restate in the first pass, the second pass reads the question exactly as before.

**Fronted and existential question frames** (`span_fronted.frames`, role `question-frame`).

- **Form.** At the start of the question: on / at / in / for / across / among, "how many", the release's entity noun, then one of:
  - do-support with an intransitive verb of occurrence after its event phrase: "did a Drift check happen / occur / take place";
  - "was / were there" before a condition ("were there two or more Drift checks");
  - a passive of "record", "log" or a verb of occurrence after its event phrase: "was a Drift check recorded / held / carried out".
- **Event phrase.** "a" / "an", the generic "the" or "any" (written "a"), a comparator with a number, a number with "or more" / "or fewer", "multiple", or no lead, before one linked event phrase (one event noun, or one released status). A bare number ("did two Drift checks happen": exact or at least?), a negation, two events, or an unknown word keeps the frame as written.
- **Restatement.** "How many <entities> recorded <event phrase> <rest>": the frame and the auxiliary become the plain head, the verb is removed. The rest is then read by the second pass, so "a Drift check more than once on a single day" becomes "more than 1 Drift check on a single day".

**A count after the one-day phrase of its event** (`span_normal._day_count`, role `count`). "recorded a Drift check on a single day more than once" is "more than 1 Drift check on a single day": after an existential day phrase, "more than once", "twice or more" or "at least twice" bounds that event on that day (at least two). Only for one linked event phrase right before the day phrase, at the end of its clause, in a question about entities, with no negation in the clause and no peak word before. Otherwise it stays as written (`day-count-scope`): two event phrases sharing the day phrase, a negation, or a count already written before the phrase ("two or more Drift checks on the same day more than once"). "at least once" there is the restated existential of the previous round, never a count.

**Detached population clauses** (`span_fronted.detached`, role `detached-population`). A clause introduced by "counting only", "considering only", "only counting", "only considering", "including only", "looking only at", "only for", "only among", "limited to" or "restricted to", then the release's entity (after an optional "the" or "those") and a qualifier opener ("that", "which", "who", "whose", "with", "having", "where"), restricts the entities exactly like a population clause. Trailing (after a comma, or with the comma added) it becomes ", for <entities> that …"; leading it becomes "For <entities> that …, what is …". Both forms were already read. "for" and "among" with their entity need no rewrite. A lead without the entity ("counting only those …") or without an opener stays as written.

**Total phrases** (`span_fronted.totals`, role `total-phrase`). "total of [the] <amount or quantity>" is "total <label>"; "net total" before the signed amount is its signed total ("net" restates the sign); "total number of <noun>s" is the total of a quantity whose released label is "<noun> count" ("total number of readings" is the total reading count). "net" before the unsigned quantity is not read.

**Exact choices for qualified totals** (`span_path._same_plans`, `_plain`). The frame's one checked plan of a qualified total is written with a leading row definition (`derive v1 = if(Leak, units, 0)`, then `sum(v1)`), and the span path composes the same total with the expression in place (`sum(if(Leak, units, 0))`). Plans are equal when they are equal once every leading row definition is written into the aggregates that use it and aggregate names are numbered in order of definition; a definition used outside an aggregate makes no claim. When the span path composes exactly that plan, the bounded choice is offered instead of the report-and-roles review, as for plain counts. The guard is the same.

**No dead option** (`span_path._span_offer`). A choice is decided by rechecking the stage obligations of the question's own wording (`synth_path._selected`), while composition checks the normal form. A composed option that fails the recheck could never be admitted, so it is never offered; with none left there is no span request, and the earlier policy applies. This holds for every form, new or not.

**Restatements** (`span_restate`, role `restatement`). One class of restatements that change nothing when, and only when, they agree with the reading:

| kind | agrees | contradicts |
|---|---|---|
| sign, on a total of the signed amount | "including negative amounts", "with refunds subtracting", "with refunds counted as negative (amounts)", "refunds count as negative", "net of credits", "subtracting refunds", "less credits" | "excluding refunds", "ignoring negative amounts", "without refunds", "refunds counted as positive", "gross", "only positive amounts", "in absolute terms"; any sign item without a signed total |
| unit | "in cents", "measured in minutes": the released unit of a measure the question names | another unit ("in dollars" on a field in cents), or no measure named |
| endpoints of a day window | "counting both the 1st and the 14th day (as inside the window)", "the first and the fourteenth day", with exactly the window's two bounds | other bounds, "exclusive", "excluding the 14th day", "not counting both ends", or no window |
| emphatic | "at all", "whatsoever"; "in total" right after an event noun or a status, in a question with no measure and no peak word | "in total" after an amount or a number ("cost more than 5000 cents in total") is a bound on a sum: not an emphatic, left as written |

- A negative amount is "negative" (or "minus") before an amount word or the amount label, or one noun of a closed class (refund, credit, reversal, chargeback, deduction, rebate) that is not a release term: on a release with a state "Credit", "excluding credits" is that state.
- **Where.** In a clause of its own, between commas or in parentheses, several items joined by "and" or commas (", in cents and with refunds subtracting,"); or inline in closed positions: a unit right after a measure ("adjustments in cents for"), and an emphatic, sign or endpoint item that ends its clause. An emphatic in a parent coverage clause ("including orders with no operations at all") keeps its words.
- **Agreeing items** are removed with their marks. Mid-sentence both commas go, unless a population clause follows the second one, which keeps its comma. A clause made only of phrases the grounding already reads ("including negative amounts", "counting both endpoints") is left as written.
- **A contradicting item** is never dropped: `Normal.refused` names `contradicting-restatement`, and `span_guard` refuses the question on every wire (`unsupported:restatement`, in `refusals` and in `violations`). The request offers only the skip.
- **Missing facts.** No word of a recognized item, agreeing or not, is ever offered: `span_gaps` reads the question with every item blanked in place, and `fact` refuses a name made only of such words.

**Missing facts are noun phrases** (`span_gaps._trimmed`, `_operands`).

- Every unread run is trimmed at both edges of prepositions, adverbs and particles ("as", "inside", "rather", "only", …), ordinal suffixes ("st", "th"), closed function words and participles that only say a value was given ("given", "assigned", "recorded", …). A run with no word left is never offered: "as inside", "st" and "th" are gone, and "dogs rather" is "dogs".
- An operation over a measure ("average", "mean", "median", "typical") is still never a fact, but its operand may be: "the average quality rating given for checks" offers "quality rating". The operand must not hold another operation word, and a generic measure noun alone ("wait time", "number", "value") is never offered. Operands the release holds ("average dye cost") are read, so they are never unread.
- The previous rule stays: verbs of occurrence, function words and recognized restatements are never gaps.

**Whole-population words** (`span_normal._collective_wholes`; chart `_Parser._collective`, `_Parser._restated_whole`).

- **Forms.** after across / over / throughout / among / from / for / in: "the whole" or "the entire" and one singular noun; "<noun>-wide"; and, at the end of a clause (or right before a peak or total word for "overall"), "overall", "in all", "across the board". Each names no grouping key and restricts nothing, like "across all networks".
- **The noun.** The release's entity or place noun, or a closed collective (network, organisation, organization, company, group, estate, portfolio, system, fleet) that is not a release term. On a release whose area noun is "district", "across the whole network" is the whole population; on a release with a state "Group", "across the whole group" stays as written. A value, a qualifier, a participle, "of" or another release term after the noun keeps it as written.
- **Hazards.** The earlier readers take "whole" in "the whole network" for a place outside the release. `span_path._whole_hazard` explains such a hazard only when the question names no foreign place once its whole-population edits are taken out, and the normalized wording names no foreign place and no other hazard. The span reading then decides; with nothing composed the request is the skip. The chart applies the same test to the restatements it parsed (`span_chart._in_whole`). A real place outside the release ("across the whole Mesa network") keeps its hazard: `request` offers only the skip for it, any reply decides no calculation, and no public call raises.
- **Missing facts.** The words of a whole-population edit ("wide") are never offered.

**A value inside a whole-population list** (`span_invariants._quantified_positions`). In "across all Ridge networks and weather stations", a whole-population list that holds a value (the lexical front end leaves it as written), every unit noun quantified by "all" or "every" in the list ranges over every unit and names no grouping key; the value is a condition of its own. Lists without a value are restated away before the guard reads them. The earlier synthesis wire offered two plans for "the highest total reading count on a single day across all Ridge networks and weather stations", both at Ridge but grouped by station and day. On directed rows where the Ridge total of the peak day (11) differs from its largest station-day (8), from the all-network day (31) and from the all-network station-day (20), both earlier plans give 8. They break `peak-rows` (an extra entity key) on every wire, and so does every plan that ignores Ridge; the question is refused (skip only). It is not answered: the list with a value keeps no rewrite.

**Tests** (`tests/test_span_frames.py`): public numerical tests in the weather fixture and novel releases (tea house; a ledger whose states include "Credit" and "Group") for every form, each with a wrong reading evaluated to another number and blocked; source ranges of every edit; frames left as written; unclear day-count scopes; the plan equality and its limits; every contradicting restatement refused with only the skip and no missing fact, and the agreeing plan blocked for it; the operand gap and its controls; fragment trimming; whole-population words that never raise; the real foreign place; collectives on another release and as release terms; the Ridge list on directed rows through the guard and `check`. The synthesis helpers are unchanged, so the established grounding still refuses every fronted frame.

**Breadth** (`tests/test_span_breadth.py`): two novel releases built in the test (ferry crossings at vessels; lab tests at clinics), each with five states, four areas, a quantity and a signed amount. Eight categories, four wordings per category and release, written before they were run and not tuned afterwards: entities over a threshold of one state; a threshold of one state and none of another; a state more than once on one day; a quantity total of one state at entities qualifying by another; a daily peak over the whole population; more of one state than another; a signed total of one state and one area at qualifying entities; one state within an inclusive day window after the entity's first event of another. Every wording must be exact (every admitted plan gives the right number on directed rows, where the plausible wrong readings give other numbers, checked separately) or refused, and none may offer a missing fact.

**What works:** fronted "On / At / In / For how many <entities> did <event> happen / occur / take place", "were there", and passive frames; a count after the event's day phrase; detached "counting only / considering only / limited to / restricted to …" clauses, trailing or leading; "total number of <quantity noun>s", "net total of <amount>"; exact choices for qualified totals whose frame plan differs only by a written row definition; sign, unit, endpoint and emphatic restatements, and the refusal of contradicting ones; operand gaps of an unsupported average; trimmed gap names; "the whole / entire <unit>", "<unit>-wide", "overall", "in all", "across the board"; no raise for a whole-population word.

**What remains** (each refused or kept on its earlier wire, never approximated):

- frames with a negation, a bare number, two events, or a transitive verb after do-support ("did the stations record"); a fronted frame that does not start the question;
- a passive with the state as the participle ("were more than three tests Rejected");
- detached clauses without the entity noun ("counting only those …"), or with an entity that is qualified only by a place;
- restatements outside the closed class or position (a sign restatement mid-clause without commas, "refunds as negative" without a verb), and one-sided windows with an endpoint restatement ("within 14 days, counting both ends");
- "net" over the unsigned quantity; "total of" a measure the linker does not read;
- a value inside a whole-population list ("across all Ridge networks and weather stations") is refused, not read as a restriction to that value;
- the operand of "rate", "ratio" or "share" is not offered as a gap; it stays an unsupported calculation.
- a restatement in parentheses, or with ordinal words ("the first and the fourteenth day"), is recognized (its words are never gaps) and removed from the normal form, but the stage obligations of the question's own wording reject its plan when a choice is decided, so no option is offered and the question is refused;
- "daily" and the other unit words are never missing facts, and "the highest daily number" is not read as a one-day peak.

## Canonical operator clauses (`span_canon`)

Closed constructions are rewritten to existing cues before grounding. Values,
numbers and every other word stay where they were written.

| written | grounded as | evidence |
|---|---|---|
| how many/much **more** A **than** B … | how many/much A **minus** B … (A − B) | comparative directly after the head cue |
| how many/much **fewer/less** A **than** B … | the same text, with `reverse` (B − A) | same |
| [a/the] **count/number of** A **exceeded / was greater than / outnumbered** the count/number of B | **more** A **than** B | measure words and verb only |
| … **was lower than / fell below** the count/number of B | **fewer** A **than** B | same |
| **the difference between** A **and** B | refused | the order, the sign and where B ends are not written |

The order of a difference is fixed by the comparative, so the reported number is
positive when the wording is true. "How many fabric batches had more A than B" has
a noun between the head and the comparative, so it stays a comparison test. Two
"than", a number after "than", a second subtraction word, an operand across a
clause mark, a second count comparison or two constructions raise, and the
question keeps its earlier path.

The original question is kept for routing, the obligations, the guards,
admission and the identity of every option.

## Possible missing facts (`span_gaps`)

An unread run is a possible missing fact unless it is provably not one:

- it contains an operation word (an unsupported calculation);
- it heads a released amount;
- it is only a closed quantity word;
- it is a purpose framing;
- every word is a closed function word, a verb of occurrence, "including", or a sign word of a named amount (`fact`).

No run is called context. This covers facts written apart from any released
noun, such as equipment a job requires or a date an adjective implies after a
temporal cue.

These runs are candidates. What is offered is the candidates passed through `span_staged_gaps.names` (see "Missing Facts As Noun Phrases" below). The model may only name one listed name or skip; with no name the request offers only the skip.

## The typed frame (`span_frame`)

The grounded tokens are partitioned into contiguous spans with one role each:

| role | content | evidence recorded |
|---|---|---|
| `head` | wh-words, a peak word, the head cue, the measure noun, the measured operands | "asks cents by 'total @cents'; minus" |
| `population` | the qualified entity and its lead words, or the counted entity | "entity introduced by 'of any'" |
| `scope` | a parent region right after the entity | "in parent region" |
| `condition` | one qualifying clause of the entity | "count: n1(rows(p1))" |
| `punct` | a clause mark | "ends the population clause" |

Three sentence shapes are read: the counted entity is the qualified one ("how
many work orders in Basin had …"); the population clause comes first ("For
fabric batches with …, what is …"); or the measure comes first ("What is the
largest total adjustment of any weather station that …"). A question with no
qualified entity is read only as one clause with a difference of two operands.

### Clause boundaries without trusted punctuation (`_Reader.boundary`; implemented)

Punctuation is neither required nor trusted alone:

- **leading population**: the clause ends where the head proves its own start.
  That is the nearest wh-word before the head cue over closed head words only
  ("what is the", "which was the", a peak word), or the cue itself when it opens
  the head ("how many", "count"). A comma or semicolon directly followed by
  closed neutral words up to the cue starts the head after it, as before. The
  same conditions are read with or without the mark; a list comma inside the
  clause stays a list comma;
- **trailing population**: a comma or semicolon before the lead words ("…,
  for fabric batches with …") only ends the head;
- **final mark**: optional;
- **ambiguity**: a wh-word or "how" inside the population clause, a second asking
  word after the head cue, or a cue with no opening word raises
  `clause-boundary`. The reader then records the same gap in the roles, so the
  role proof fails and no plan from any wire is admitted. A plan is never
  accepted merely because it groups by entity.

The head span records how its start was proven ("from 'what' without a clause
mark", "after ','"). A missing mark never waives an obligation: the scope verdict,
the proof against the frame's readings and every guard read the same frame.
Tests: `tests/test_span_boundary.py` covers omitted, replaced and added marks
over leading and trailing populations in three domains, the choice, roles and
written routes, and the unproven and ambiguous cases.

### Connectives, "whose" clauses and totals inside a clause (implemented)

- **A closed neutral verb as the connective** (`_Reader.connective`): after the
  entity, a word that grounding admits only as closed vocabulary (or a regular
  variant of it) opens the qualifying clause when a condition follows it directly
  ("stations showed at least 2 …"). It also leads a condition, and opens the next
  condition after "and" or a comma ("… and showed a Leak check"). Prepositions,
  articles, joiners, asking and grouping words, and every cue, are never
  connectives, so "batches at Amber with …" stays unread.
- **"whose"** opens a clause like "that" or "with".
- **A total word later in a clause** with an amount number ("whose Leak checks
  totalled more than 500 cents") is a total per entity, never one row.

### Anchored day windows (opt-in; implemented)

These forms are read as a window on the anchor, before "after", "before", "on or
after", "on or before" and the other cue words:

- one-sided: "within N", "at most N", "no more than N", "less/fewer than N", "at
  least N", "more than N", "exactly N" or a bare N days;
- two-sided: "between M and N days", "from M to/through N days", "M to/through N
  days", "at least M days but at most N days";
- the adjacent day: "the day", "the next day", "the previous day".

- **grounding** (`synth_ground.ground(..., windows=True)`): each distance becomes
  numbers of unit days, flagged `window`; a two-sided one keeps both endpoints
  (`ge M`, `le N`, inclusive). The distances are validated by
  `relation_time._distance`, the earlier time route's own reader: "within N" is
  1..N, "less than N" 1..N-1, "more than N" N+1 and up, M..N inclusive, the
  adjacent day exactly 1. The operator comes from the words, never from the
  values: "within 1 day on or after" is 0..1, never collapsed to exactly 1. An
  unreadable range ("between M or N") raises;
- **frame**: the window number written directly before the cue is consumed by the
  anchor phrase, so the frame captures direction (the cue), strictness ("on or"),
  the endpoints (the row's day and the entity's first or last matching event),
  the bound, and the anchor's ownership and order (first/last);
- **program** (`synth_program.parse(..., windows=True)`):
  `day>first(R) within nN` and `day>first(R) within nA to nB`;
- **check** (`synth_check.precheck/verify(..., windows=True)`):
  - every window number is used exactly as a window, of unit days;
  - the upper (or only) one ends directly before the anchor's own cue, or its
    "on or";
  - a two-sided one is `ge` then `le`, adjacent, low <= high, and low >= 1
    unless the cue is inclusive;
  - every other check is unchanged;
- **lowering** (`synth_lower.lower(..., windows=True)`): the strict or inclusive
  order with the anchor, and the compiler's `days` difference (`expressions.days`,
  end minus start) bounded by each number: `[op, ["days", anchor, "day"], N]`
  after, `["days", "day", anchor]` before.

The windows apply to event counts (flat), existence and counts per entity, and
the distinct entities they qualify.

**Anchors and same-day inclusion:**

- an entity without an anchor event never matches (its anchor is null), and an
  absence or zero-admitting count over a window is refused (`anchor-under-absence`);
- a same-day event is included only by an inclusive cue ("on or after");
- a zero lower endpoint is refused, as the earlier reader refuses it.

**Guard fixes:**

- the `order` guard's cue reader now reads the distance written before "on or"
  ("within 3 days on or after X" is 0..3, previously misread as unbounded);
- the `daily` reader treats "N days on or after" as a delay, never as a
  calendar-day group.

The `order` guard reads exactly these bounds as the cue's interval, so a window
plan meets the same interval obligation as every inherited one.

**Normal form.** The scope normal form merges all bounds on the same two date
points into one interval. That holds inside one conjunct, across separate
conjuncts and across separate row filters. So `day > v0` with
`days(v0, day) <= 3` and the earlier relation route's `days(v0, day) >= 1` with
the same upper bound are one relation. It also reads the distinct entities of
filtered rows as entities with at least one such row, so an equivalent earlier
plan stays proven (this fixed the rejected 3-calendar-day relation route).

**Endpoint modifiers** (opt-in, `windows=True`): "inclusive", "inclusively",
"inclusive of both endpoints", "both endpoints included", "including the
endpoints" and the like are read wherever they stand: before the range, between
it and its cue, or as a trailing clause with its mark. Each restates that both
written endpoints are included, which the two-sided range already states, so it
is removed as a whole phrase and recorded in `Grounded.restated`. It is read only
beside a two-sided day range with a cue. With a one-sided window, beside an
excluding word, or twice, grounding raises and nothing is composed. The bounds
stay exactly the numbers written. The guard's interval reader skips a modifier
between the range and its cue. The gap reader never offers a modifier, or a lone
unit word, as a missing business fact.

"at least M days but no more than N days" keeps both endpoints in grounding and
now in the guard's interval reader too (it used to drop M). "1 day" in such a
range is the unit of a distance to a cue, never a calendar-day group.

**Defaults.** Every new argument (`windows`, `opened`) defaults to off:

- `ground` reads no window, `Bound.window` is always false, and the parent's
  day stays unsupported;
- `parse` has no `within`;
- `precheck`, `verify` and `lower` are the established ones.

Only the span path passes `windows=True`. The established synthesis baseline,
its routes and its tests are unchanged. `tests/test_span_reader.py` checks this:
grounding without a window phrase is identical with and without the flag, and
without the flag a window is never parsed, prechecked or lowered.

Conditions are split at a joiner (",", "and", "but") or a finite verb after a
completed noun phrase, when what follows opens a condition: a quantifier, a
written number, a value or a comparative. Each condition has one closed
quantifier, and its kind fixes its test:

| condition | program test |
|---|---|
| a written count of rows: "at least 2 Drift checks" | `nN(rows(R))` |
| a count of distinct days or places | `nN(distinct(day|area,R))` |
| existence: "a/an/any …" or a bare value | `any(R)` |
| absence: "no/without/never/not …" | `none(R)` |
| universal: "only …" | `all(R)` |
| a total amount: "a total dye cost above N" | `nN(sum(f,R))` |
| an amount without a total word | `nN(sum(f,R))` or `any(R and nN(f))` (both kept) |
| an amount written for each row | `any(R and nN(f))` |
| the parent amount against N | `nN(budget)` |
| "more/fewer A than B" | `M(A) > M(B)` / `<`, unit from the wording |
| a parent region after the entity | `pN`, `not pN`, or a kept set of regions |

`R` is the conjunction of the value runs inside the condition's own noun phrase.
Values of one kind joined by "or" are one run; "and" between values of one kind
(pooled or both) raises. A negation directly before a run negates it. A number
inside a phrase bounds single rows of its amount.

The head reads one operand, or two around one "minus". After the second
operand's noun:

- a value of a kind the first operand also has is the second's own;
- a value after a finite verb ("were recorded at Amber") applies to both;
- otherwise both readings are kept, and each is checked and offered.

A value after a finite verb inside the first operand ("A were recorded at X than
B") raises, because whether X restricts B too is not written.

### Time-ordered relations (`_Reader.dated`)

A temporal cue in a measured operand, an existence condition or a row-count
condition opens one anchor phrase. The phrase has four parts:

1. the cue: after, later, following, subsequent (`>`); before, earlier, prior,
   preceding (`<`); "on or …" makes it inclusive (`>=`, `<=`);
2. owner words (their, its, each <entity>), optionally "the day of";
3. one first/last word;
4. the anchor's own values and amounts, then its event noun, then optionally:
   - a day word ("… first Drift check date");
   - an ownership ending "of/for/at/in each|every <entity>" or "per <entity>".

The reported side may restate its own day as "on days" before the cue ("Leak
checks recorded on days after …"). The anchor filter and the report filter are
kept apart: values before the cue are the report's, values inside the phrase are
the anchor's.

The phrase becomes one row part, `day>first(R)` or `day<=last(R)`. It lowers to a
per-entity window of the first or last matching day, followed by the comparison
on the reported rows. Values before the cue belong to the reported rows, and
values and amounts inside the phrase belong to the anchor. `synth_check._temporal`
then binds direction, strictness, the anchor values and the numbers again.

What is refused, each with its reason code:

| wording | reason |
|---|---|
| a value after the anchor noun ("… first Drift check at Ridge"): either side | `anchor-trailing-value` |
| no first/last word ("after a Drift check") | `anchor-without-first-or-last` |
| "since", "until": strictness not written | `temporal-unclear-strictness` |
| absence, universal, or a count that admits zero over an anchor | `anchor-under-absence` |
| an anchor in a difference, a comparison, a distinct count, an amount condition | `temporal-position` |
| "the same <entity>" in an ending (the checker's "same" asks for a grouping) | `anchor-same-owner` |
| a pronoun owner in an ending ("of their station"): the shared ownership check reads only a possessive before first/last or an each/every/per <entity> in the sentence | `anchor-owner-not-each` |
| any other ending | `anchor-owner-ending` |
| a singular day before the cue ("a day after", "on the day after"): may be an offset of exactly one day | `anchor-day-offset` |

An entity without any anchor event has no anchor day, so none of its rows
compares as later or earlier, and it is never counted. That is why absence over
an anchor is refused: there, a station without any Drift check would qualify
vacuously, and the wording does not say whether it should.

A question with no qualified entity may now report a single measure ("How many
Leak checks were recorded after each weather station's first Drift check?"). An
entity there may appear only as the owner of a first/last anchor.

### Qualified parent totals

"The total authorised amount of work orders that had at least 2 Completed
operations" is a parent-grain plan: one row per permitted parent, child counts
rolled up with zero for parents without children, the parent amount summed once
per qualifying parent. Absence (`none`) and a zero count (`no operations`) admit
parents without children. The `parent-once` guard refuses any plan, inherited or
new, that sums the parent amount over child rows.

Two semantics-preserving variants are read:

- **A stated once-per-parent count.** Grounding removes "count each <entity>
  once" and asks the checker for a report in entities. For a parent amount summed
  per qualifying entity, the parent-grain plan already sums each parent once, so
  `span_compose.restated` lifts only that requirement. Any other report keeps
  it: "the total charge …, count each work order once" is refused at `unit`.
- **Child amount thresholds**, either in the qualifying condition ("with a
  Completed operation costing more than 5000 cents") or on the reported children
  ("the total charge of Completed operations costing more than 5000 cents for
  work orders with …"). Both are parent-grain rollups of the released compiler.

When the earlier wire offered nothing at all (`open`), the bounded builder's
verified, guarded options are offered if any exist.

### Coverage

`read` raises unless all of these hold:

- the spans tile the tokens;
- every released value position and every written number is bound exactly once;
- every closed operator cue and every measure noun is consumed by the role that
  uses it.

A closed neutral word may stand inside a span only as a connective. It is a word
grounding already accepted as carrying no condition, and the span's role is fixed
by its cue words, not by it. No unread word reaches the frame: grounding refuses
it first, so no unknown modifier is dropped and no arbitrary word is called
context. No synonym is linked: the frame uses only release values, release field
nouns and the closed lists of `synth_ground`.

## Composition (`span_compose`)

The product of the frame's alternatives is rendered as `synth_program` text, at
most 64 texts. There is no new program language. Every text passes
`synth_check.precheck`; at most 12 may go on to `verify`, which runs:

- syntax, meanings, unit, wording;
- lower, compile, consistency, output, screen;
- obligation, admission;

and then the `span_guard` obligations. Equal typed plans are merged. 1 to 6
distinct plans are offered; otherwise nothing is offered. Every candidate keeps
its named verdict for audit.

When nothing is composed, `Composed.reason` (and `audit()["reason"]`) records a
machine-readable code for the first stage that stopped:

| code | stage |
|---|---|
| `canonical:unordered`, `canonical:partial` | canonical construction |
| `unsupported-field:parent-day`, `unsupported-field:note` | grounding saw an unreleased field |
| `calendar-window` | grounding saw a calendar period |
| `unread-words` | grounding saw a possible missing fact |
| `ground-refused`, `ground-unlinkable` | any other grounding refusal |
| `frame:<code>` | the frame's own codes; `frame:unexplained-token` otherwise |
| `programs:too-many-alternatives`, `bounds:too-many-checked` | bounds |
| `verify:<stage>` | the most frequent named rejection of the checker or a guard |
| `options:too-many-readings`, `options:identity-collision` | the offer |

Frame codes: `anchor-trailing-value`, `anchor-without-first-or-last`,
`anchor-noun`, `temporal-unclear-strictness`, `anchor-under-absence`,
`temporal-position`, `flat-clauses`, `flat-unit`, `peak-without-groups`. Every
other frame refusal is still a plain `ValueError`, reported as
`frame:unexplained-token`.

## API (same contract as `synth_path`)

- `request(question, release) -> dict`: `messages` and `response_schema`.
- `decide(question, response, release) -> Decision`: `sql`, `blocked` (the
  explicit skip, not attempted; or a reused earlier decision whose plan breaks
  an obligation, attempted), `invalid`, `incomplete`, `gap` (abstain only).
- `program(question, response, release) -> dict | None`. A span option gives
  `mode="span"`, `typed`, `report`, `roles` (`program`, `meanings`, `binding`,
  `source="span"`, `frame`, `canonical`), `explanation` and `sql`. A kept earlier
  option gives exactly what its own wire returns.
- `route(question, release)`: `"outside" | "refused" | "stage" | "prior" | "synth" | "span" | "guarded"`.
- `kind(question, release)`: `"span" | "guarded" | "refused" | "abstain"` or the
  synthesis kind.
- `binding(question, release, typed)`: the 16-hex identity of question, release
  and plan.
- `check(question, program_text, release)`: the verdict on the span reading.
  It is `ungrounded`, `rejected at <stage>`, `rejected at guard` (with the names
  of the broken obligations), `rejected at frame` (the frame does not derive the
  program, so the span route would never offer it) or `admitted`.
- `audit(question, release)`: route, kind, `base`, `policy`, every inherited plan
  with its guard verdict and whether the frame derives it, possible missing
  facts, the composition stage, canonical rule and text, the frame line, every
  span with its role, evidence and tokens, every candidate with its verdict, the
  options and the body size. Two more entries:
  - `roles` (`span_reader.summary`): whether the question qualifies a
    population, the asked unit, each clause with its span, kind and bindings, and
    every gap. This is what the role proof checks;
  - `evidence` (`span_lexicon.summary`): lexical linkage of every span, with each
    unlinked span's note and source. Audit only.

## Development examples and tests

`trial/span_examples.py` holds invented families over the three fixture
bindings. Each family is one plan in three wordings, written from the lowering
rules. `REFUSED` cases ground but must not be read, and `CANON_REFUSED` cases are
refused before grounding.

| family | shape | release |
|---|---|---|
| `PEAK` | peak of a total over entities qualified by a count and two described rows (five units) | events |
| `SCOPED` | difference of two scoped totals per entity qualified by a count | events |
| `COMPARED` | "more A than B" beside a count condition | events |
| `ABSENT` | parent region, zero qualifying rows, a count and a described row | parents |
| `DIFFERENCE` | "how many more/fewer … than", with a place shared after a finite verb | events |
| `COUNTS` | "more A than B", "the count of A exceeded the count of B", "a number of A greater than the number of B" | events |

Guard examples:

- `DAILY` is a threshold per station per day. The wrong plans count across all
  stations on a day, or across all days of a station.
- `COUNTS` comes with a co-occurrence plan and contradictory plans.
- `BOTH` is the counterexample where co-occurrence is right. `PEAK_DAY` and
  `NOT_DAILY` are counterexamples where a single key is right.
- `GAPS` holds missing facts and unsupported calculations.
- `ORDERED` holds seven anchored relations: strict, inclusive, before-last, a
  reported-side predicate, an anchor-side amount, beside a count condition, and a
  count of later events. `UNORDERED` is the same relation without its ordering.
- `PARENT_TOTAL` holds four qualified parent totals, including absence and no
  children. `FANNED_OUT` sums a parent amount over child rows.
- `TEMPORAL_REFUSED` holds the near-misses, each with its recorded reason code.
- `ORDERED_VARIANTS` holds the same relations as event-day phrases and ownership
  endings. `PARENT_VARIANTS` holds a stated once-per-parent count and child amount
  thresholds on both sides.
- `PARENT_DAY` holds a child day against its own parent's opening day.
  `PARENT_DAY_RIGHT` and `PARENT_DAY_WRONG` hold direct differences that state the
  cue exactly and that do not; the right ones are also confirmed numerically in
  the tests.
- `tests/test_span_temporal.py` covers the frame, composition, guards and public
  reachability for these, the strict/inclusive distinction, a written-program wire
  turned into a choice, and the reason of each near-miss.
- `SCOPE_CASES` holds leading and trailing qualification, with the separate value
  on the qualifying side or the report side, in two released domains.
  `scope_plan` generates every placement of that value: qualifying aggregate,
  reported aggregate, both, neither, and a row filter before aggregation.
  `ABSENT_ORDER_MORE` holds absence, universal and zero-admitting counts over an
  anchor through passive verbs, alternatives and value conditions.
  `PRESENT_CONTROLS` holds a positive amount at zero, a zero event count in a
  separate condition, and an absence in a separate clause.
- `tests/test_span_scope.py` covers:
  - the two representations;
  - that exactly the correct placement passes, in both directions;
  - that a report filter never becomes an existence check;
  - public reachability of the frame plan with no wrong placement reachable
    through any reply form;
  - written wrong placements never admitted;
  - absence declined on every wire, with written programs still attempts;
  - the binding frame refusal;
  - the controls.

Tests, one file per layer:

- `tests/test_span_canon.py`: rewrites, order, count comparisons, untouched
  comparisons and bounds, and every partial or unordered construction.
- `tests/test_span_frame.py`: tiling, roles and evidence, the bindings of each
  family, fixed versus kept readings, and every refused wording.
- `tests/test_span_guard.py`: each obligation on correct, wrong and counterexample
  plans for equivalent wordings.
- `tests/test_span_compose.py`: plans reached by every wording (structural
  equality), named rejections, `rejected at guard`, `rejected at frame` for
  subtraction order and shared modifiers, and the refused constructions.
- `tests/test_span_path.py`:
  - each wording reaches its plan at the public entrypoint, whatever wire offers
    it. Every valid reply form is enumerated: choice, report with roles, accept. At
    least one real admission must carry the expected plan (up to aggregate names)
    and SQL; on a choice wire its identity and digest are checked too. Every
    admitted plan is guard-clean;
  - unsafe inherited options are never offered or admitted;
  - a reused written-program wire blocks an unsafe admitted plan;
  - safe built options stay offered and decide as before;
  - safe earlier wires are byte-identical;
  - missing facts and calculations;
  - hazards, grammar, attempts, stale identities, side channels, audit and parent
    grain.
- `tests/test_span_proof.py`: the proof against frame readings, structural
  mutations blocked at the public guard, and the soundness of output grain and
  entity support. A window count summed over rows is never an entity total. A
  prefilter distributes only where empty entities cannot qualify, and never under
  an absence or upper bound. Parent prefilters keep every parent. Test plans are
  built fresh by typed builders, so nothing mutates nested data in place.
- `tests/test_span_boundary.py`: omitted, replaced and added clause marks
  (`PUNCTUATION`, `UNPUNCTUATED`), the same frame and options, the scope proof on
  the choice, roles and written routes, and the unproven or ambiguous boundary
  (`NO_BOUNDARY`, `TWO_ASKS`), which admits no plan.
- `tests/test_span_lexicon.py`: lexical evidence in three domains. Linked
  questions name the source of every span. Operations, calendar periods, unclear
  time bounds and unknown runs are unlinked with their note and kept whole. The
  audit carries the evidence beside the roles that decide.
- `tests/test_span_reader.py`:
  - the role proof alone, with the frame removed from the reading: exactly the
    correct placement of every scope case passes, and every wrong plan of the
    connective and total families fails, including a grouping by place;
  - the public decisions for the new wordings (`CONNECTIVE`, `TOTALLED`): every
    enumerable reply is decided, only the correct plan is admitted, and every
    wrong plan is blocked as an attempt;
  - a qualified population the reader cannot place (`UNREAD_POPULATION`) admits
    nothing;
  - the anchored windows (`WINDOWS`, three domains): composed, lowered with the
    compiler's day difference and admitted; a flipped direction or a dropped
    bound is rejected;
  - the defaults: grounding without a window is identical with and without the
    flag, and without the flag no window is read, parsed, prechecked or lowered.
- `tests/test_span_roles.py`:
  - a daily threshold whose counted events each meet an amount. Two correct
    plans (one with the amount distributed into a row filter) and two correct
    written programs pass. A separate count of expensive events, a sum of
    charges, no daily grain, a reversed amount, entity-days reported, and the two
    wrong written programs are blocked;
  - the article-day positive control;
  - a report-only threshold: the prefilter, moved, both-sided, dropped, negated,
    reversed and sign-flipped placements are blocked by the frame proof and by
    the role proof alone. So are missing or negated shared statuses. The
    correct plan stays composed, and the written prefilter is an attempt;
  - typed windows in three domains (two-sided, inclusive, one-day, adjacent, both
    directions): every composed plan admits exactly the written days. Every
    endpoint widened or narrowed by one, reversed or dropped breaks `order`; a
    flipped direction, a dropped endpoint and a dropped window are rejected; an
    absence over a window is never answered; the defaults reject every window;
  - a qualified relation to the parent's request day keeps its exact earlier
    plan, with wrong-direction and wrong-status controls;
  - a verb comparison ("outnumbered") in both directions and non-strict.

## Coverage of this slice

Within the closed vocabulary, from the clause rules and no question text:

- multi-clause qualification of entities with any number of conditions up to
  six tests, mixing counts, existence, absence, universals, amounts, parent
  amounts, parent regions and at most one comparison (the checker binds one);
- peaks, totals and parent amounts over the qualifying entities;
- arithmetic across scoped populations: a difference of two operand-local
  measures, flat or per qualifying entity;
- the difference wording "how many/much more/fewer/less … than", ordered by the
  comparative, and comparisons written as "the count of A exceeded the count of
  B";
- zero qualifying rows of a parent population, lowered at parent grain;
- time-ordered relations between two event classes, anchored on each entity's
  first or last matching event, strict or inclusive. They can carry predicates on
  the reported side and on the anchor side, alone or beside other conditions of
  the entity;
- qualified parent totals, summed once per parent, including absent children.

## Boundaries

Not read by the frame, so the earlier wire is kept:

- ranking (rank first/last without a temporal relation), calendar days, kept
  ties;
- absence, universals or zero-admitting counts over an anchor; "since" and
  "until"; more than one temporal relation (the checker binds one);
- the parent's own day against a child day: the frame does not read the opening
  day (`unsupported-field:parent-day`). An inherited route that computes it with
  the compiler's `days` difference is kept, guarded by `order`;
- calendar windows and date literals: no trusted form exists in the program
  language or the shared consistency check (`calendar-window`);
- averages, ratios, rates and percentages;
- top-N and lists;
- grouping by area or day;
- distinct-count heads;
- a place between the entity and its clause ("batches at Amber with …"); this is
  a qualified population, so every plan is refused, never passed by the fallback;
- a region inside a row condition;
- "and" between two values of one kind;
- disjunctions of conditions;
- more than one subtraction;
- a population clause before the head with no wh-word or opening cue
  (`clause-boundary`), or two asking words;
- an unread word anywhere.

The long-term list (first/last and calendar windows, grouped comparison of
mutually different criteria across groups other than the entity) needs new frame
roles. Calendar windows also need a compiler form that the shared consistency
check accepts.

## Risks

- **Absence over order is always declined.** No route currently answers "no X after
  their first Y", even where the wording would make missing anchors explicit. Some
  over-refusal follows: a value negation directly before a negated verb in the
  same condition is read as absence.
- **Sequences are always declined.** "and then", "afterwards" and "subsequently"
  refuse every plan, because no released form states an ordered sequence of two
  conditions.
- **The full scope check needs the frame.** The two-direction qualification/report
  check runs only where the clause frame reads the whole question. Where the
  frame yields no reference for a qualified question, the role proof decides. It
  is stricter than equivalence in places (a correct plan whose clauses the reader
  splits differently, or a comparison phrased outside its sides, is refused) and
  never weaker on grain, report, clause binding or extra conditions. Flat
  questions without a frame keep only the weak rule.
- **The empty-entity rule is conservative.** Only counts and conditional sums are
  evaluated over no row; a condition on a range, a peak or a parent field never
  proves exclusion, so some equivalent prefiltered plans are refused.
- **Phases are found structurally.** An inherited plan that restricts rows in a
  shape these rules do not read (a derived flag, a nested regrouping) is placed by
  the nearest rule, which may over- or under-refuse.
- **Repeated values are shared.** A value written on both sides (the same status
  in the condition and the report) carries no placement obligation; only the
  values written on one side do.
- **The absence reader is lexical in its stops.** It ends a condition at a
  positive quantifier or a clause mark. A positive quantifier inside a negated
  phrase that it does not see ("no checks among a set …") could end the scan early.
- **Token assumptions of the newest forms are unverified until the next QA run.**
  These come from reading the grounding code and may be wrong; a wrong one fails
  closed and its test fails. The newest are:
  - possessives reduce so that first/last follows the entity or "their";
  - "zero" grounds as `0`;
  - "on days", "the day of" and "check date" are not consumed as a daily scope;
  - "Count each <entity> once." is removed by grounding.
- **Coverage is measured by QA, not here.** QA reported a regression from 18 to
  17 of 36 development wordings, caused by the `order` guard refusing a correct
  direct opening-day plan. This revision fixes that cause; the new coverage is
  not known until it is measured.
- **Earlier exactness is guarded, not proven.** A guard-clean earlier choice is
  kept unchanged, even when it shares no plan with the frame. The guards are
  general obligations, not a proof of meaning: an earlier option that breaks none
  of them but misreads the question stays offered.
- **Guards over-refuse by design.** Any free comparison cue without a number
  needs a measure comparison. Any one-day phrase with an entity needs both keys.
  Rare correct plans, for example a same-day-as anchor computed by a window, can
  be refused.
- **Missing facts are wider.** Every unread run that is not an operation is now
  a possible fact, so a context phrase can be named as one. That yields a gap,
  never a number.
- **The chain does not bind subtraction order.** `synth_check` admits `A-B` and
  `B-A` alike. On the span route only frame-derived texts are offered, and
  `check` reports `rejected at frame` for the other order. A written program on
  the synthesis route keeps that gap.
- **Two readings stay two options.** An amount without a total word, or a
  modifier after a participle, yields two verified plans. The model must choose
  or skip; the compiler explanation is the only evidence it sees.
- **Canonical text is a grounding device.** The rewritten text is never shown.
  `requested` and the consistency check read it, while the obligations and
  admission read the original question. A shared reader that treats "minus" and
  the comparative differently would fail closed, not open.
- **Closed lists.** Openers, leads, connectors and finite verbs are closed sets
  in `span_frame`. A neutral word with an unexpected meaning in rare phrasing can
  still pass as a connective, as in the synthesis path.
- **Budgets.** The request bound (8400 bytes) is enforced when the request is
  built. The reply is a 16-hex enum or a skip, far below 512 completion tokens.
  The completion limit itself is set by the runner, not by this body.
- **Governed synonyms are not built.** Paraphrases of released names still stop
  at grounding. The route for them is a proposal approved by a person, then
  linked by the release. It is never linked silently in code.

## Next layer: open-language grounding to typed roles (design; the implemented parts are listed at its end)

**Why.** Safety now holds across the wires, but coverage plateaus: 19/36
rewordings, 2/9 extra event questions, and at best 3/15 on the earlier hard set
(1/12 calculations). Those figures are QA's. The dominant stops are:

- grounding refuses any unread word;
- a temporal window has no form.

The closed vocabulary of `synth_ground` is a gate. It cannot tell a paraphrase of
a released name from an unreleased fact, so it refuses both. The next layer
replaces that gate with evidence, without letting any model compute, link
silently or widen scope.

**1. Spans, not words.** The question is segmented into spans: maximal runs
between the anchors the release already proves (values, field nouns, numbers
with comparators, cues). Each span gets one candidate role from a closed set:

| role | what it is |
|---|---|
| entity, event | the populations |
| value of field F | a status, place or region |
| measure of field F | an amount |
| comparator, number with unit | a bound |
| temporal relation, calendar window | time |
| scope restatement | the release's own scope ("visible", "approved …") |
| purpose | a framing clause, never a condition |
| unread fact | a possible missing business fact |
| unsupported operation | average, ratio, … |

Roles are proven where the release proves them (today's linker). Everything else
stays unread and keeps its span; nothing is erased.

**2. Candidate evidence, compared to the span.** For an unread span the
deterministic layer lists the release's candidate referents of every type the
span's position allows: values of the field a neighbouring noun names, field
nouns, entity and event names. Each candidate carries its evidence: the
release's own labels, approved synonyms, morphology of the release name, and the
governed knowledge item the label came from. A candidate is linked only when its
evidence is an **approved** synonym or a proven morphological variant (as
`known` does today). Anything else stays a proposal: it becomes a governed
synonym proposal for a person to approve, never a silent link. A span with no
approved evidence keeps the earlier behaviour: an abstain with that span as a
possible missing fact, or a skip.

**3. One bounded request, unchanged.** Where a span has several approved
candidates, or one candidate and the reading "fact", the alternatives join the
existing choice: each alternative is a fully grounded question reading, composed
and checked to a plan, and shown as its compiler explanation. The model still
names one identity or skips. No second request, no free text, no model-computed
value.

**4. Explicit calendar and window semantics.** Windows become typed terms of the
frame, lowered only to forms the compiler already accepts and the guard already
checks:

| wording | typed term | lowering |
|---|---|---|
| "within N days after X", "between M and N days after X", "the day after X" | relative window on a pair of date points | integer bounds on `days(anchor, day)` (the existing `order` reading) |
| "in the first N days starting with the earliest Y" | cohort window | a window min over the opening day, and a bound on `days(v, opened)`, as the earlier time route already lowers it |
| "in a calendar month", "the last day of a month" | calendar term | `month(day)` and the adjacency forms the earlier time route emits; only where `relation_time` / `frame_time` prove them |
| "this quarter", "last year", a date literal | relative or literal period | unsupported: no released clock or literal form; declined with `calendar-window` |

Each term records its endpoints, strictness and reference point, so the `order`
check compares interval to interval exactly as today.

**5. Safe abstention without a vocabulary gate.** A reading is offered only when
every span has a proven or approved role. Abstention is then a typed verdict per
span, not a refusal of the whole question on the first unknown word:

- `fact`: a possible missing fact, offered to the abstain wire;
- `operation`: unsupported, never a fact;
- `calendar`: an unsupported period;
- `purpose`: a framing clause.

The guards, the scope proof, admission and the single bounded request stay
exactly as they are. Every grounded alternative passes the same chain, and a
span's link is part of the option identity, so a stale or unapproved link can
never bind.

**What would change in code.**

- `span_frame` would accept span roles from a role table instead of reading tokens
  only.
- `span_scope.verdict` would carry the role table into the proof.
- A new pure module would list candidate referents with their evidence from the
  release and the approved synonyms.
- A proposal record would carry unapproved candidates to a person.

### Implemented so far, separately from the design

- **Clause boundaries** (`span_frame._Reader.boundary`): implemented, see the frame
  section. The head start is proven from closed head words; marks are optional.
- **Typed spans as effective roles** (`span_reader`): implemented, and they decide.
  The spans are converted into population, clause and report roles with their
  offsets and bindings, normalized across leading, trailing and counted-entity
  forms. The role proof binds every route wherever no reference reading decides.
- **Lexical evidence** (`span_lexicon`): audit only. It records each span's kind,
  source and linkage. Linkage is never sufficient proof, and an unlinked span is
  never an abstention on its own. The earlier `possible-fact` and `read` labels
  are replaced by `unread` with a `listed` flag, and `linked`.
- **Connectives, "whose", in-clause totals**: implemented in the frame.
- **Anchored day windows**: implemented, opt-in, through grounding, program,
  check and lowering, with every default unchanged. This covers one- and
  two-sided ranges, inclusive starts, and the adjacent next or previous day, both
  directions, for event counts and per-entity counts and existence.
- **Exact clause ownership**: implemented in the role proof:
  - per-event numbers are bound to their own count, at daily grain too;
  - report-only thresholds never appear in qualification;
  - polarity and alternatives are kept;
  - verb comparisons are read;
  - shared values must restrict the report positively.
- **Daily grain**: implemented as its own normal form (`entity-day`), required
  exactly where the wording groups by day.
- **Earlier exact temporal routes**: kept reachable by proving the non-temporal
  roles and letting the guard's exact `order` obligation prove the relation,
  including a relation to the parent's request day.
- **Paraphrase acceptance**: grounding links each label's last word, regular
  plurals and verb forms. The lexical front end adds count, quantifier,
  comparator, day-field-label and possessive forms (see "Lexical front end").
  Synonyms need approved release forms; none is invented in code.
- **Calendar periods**: not implemented ("last month", "this quarter", date
  literals). There is no released clock or literal form.

Questions that remain unsupported on the span route:

- averages, rates, shares, ratios and percentages;
- calendar periods, date literals, "since" and "until";
- a zero lower window endpoint ("between 0 and 3 days");
- on the span route's own composition, windows on the parent's opening day (an
  earlier route's exact plan is kept), and the note field;
- a paraphrase of a released name that the linker does not read;
- refused on every wire rather than answered by an unproven fallback:
  - a leading population with no proven head start;
  - a place between the entity and its clause;
  - a universal or kept ties in a qualified question;
  - any qualified question whose roles have a gap;
- more than one temporal relation;
- a clause whose counted events carry two amounts, or a count and a total in
  one clause.

Also remaining after the evidence revision:

- **Lexical front end** (superseded: see "Lexical front end"). Repetition
  words, occasions, article-less count phrases, "multiple", negated bounds, day
  field labels and plural possessives are now read. An unknown word and a
  scope-wide business term still compose nothing.
- **Narrow alternatives.** Alternative splits still start only after an
  eliminated or unread reading; there is no full chart over every boundary.
- **No complement report.** A report on the complement of the qualifying days
  is refused rather than lowered.
- **No universal day domain and no regrouped peak.** Both are refused on every
  wire (`unsupported:universal-days`, `unsupported:separate-grain`), not
  answered.

Also remaining after the ownership revision:

- the alternative splits only run after a reader gap, and offer at most one more
  cut or one merge. A mistaken split that still reads completely is not
  revisited;
- the ownership invariants place absences only on event phrases with a value or
  an event noun after the quantifier. Other zero wordings make no claim there,
  and stay with the reading's exact equivalence;
- a negated total, and absence over an anchored event, are refused rather than
  answered;
- coverage on ordinary paraphrases is not measured here; a QA run is needed.

Also remaining after the polarity revision:

- two-grain questions (a daily qualification with an all-events report) are
  unsupported, not answered;
- parent-relative conditions at parent grain are not composed (flat ones are);
- a general compositional path for parent masks (regions with parent measures
  counted once and windows relative to the parent day in one qualified question)
  is not implemented. Regions and parent amounts are read by the frame as before;
- repeated bounds or units are not read as restatements, even when equal;
  a question writing one is refused;
- the invariants are deliberately narrow (absence, per-event subject). They do
  not certify a plan; they only refuse two classes of wrong ones independently.

Real limits of the bounded parser in this revision:

- it reads only qualified populations after a generic frame stop or a
  calendar-day grouping. Flat questions, differences in the head, distinct-count
  heads and qualified heads that count entities with their own values stay with
  the frame;
- its spans are the reader's clause segmentation. A clause the reader splits
  wrongly is read wrongly in the same way by composition and approval (they
  agree, and the checks still bind), so a correct plan in another shape can be
  refused;
- alternatives are bounded at two per span and come only from the amount
  reading. Attachment ambiguity of a value between head and clause is not
  enumerated; such a value is placed by its span;
- an endpoint modifier is read only as restating a two-sided range;
- coverage changes were not measured here. The development set, the
  work-order questions and the old hard set need a new QA run.

## Extension path

- New condition kind: one closed quantifier in `_Reader.condition`, one program
  test of `synth_program`, an example plan written from the wording, and a
  refused wording.
- New head shape: one branch of `read` with its own span role evidence, and its
  report in `span_compose._report`, using only `synth_program` forms.
- New canonical construction: only when it rewrites operator words to an
  existing cue, with its partial forms raising.
- No literal, case text, domain value or benchmark item belongs in any of these
  files.

## Staged Reader (`span_staged`; Implemented)

A specification-style question states a calculation over several sentences: a scope, a quantity per entity or per area, a bound that keeps some entities, the number to report, and sentences that clarify how to count. The readers above read one clause frame and stop on such a question. The staged reader reads it sentence by sentence. Each sentence becomes a stage of one typed plan, a clarification that agrees with the plan and changes nothing, or the reason the whole question is refused.

```mermaid
flowchart TD
    Q[Question] --> T["span_staged_terms.sentences<br/>sentences, stage markers, release terms, numbers, dates"]
    T --> G["span_staged_grammar.read<br/>every reading of each sentence as typed acts"]
    G -->|a sentence has no reading| R[Refused: no plan]
    G --> A["span_staged_spec.assemble<br/>acts in order become one specification;<br/>each clarification must agree with it"]
    A -->|acts do not assemble, or a clarification contradicts| R
    A --> L["span_staged_plan.lower<br/>the specification in the released plan language"]
    L --> C["prepare and widened<br/>released compiler, plus a checked day literal"]
    C --> S["portable_admission.screen and assess"]
    S -->|two readings give different plans, or a check fails| R
    S --> P[One verified plan]
```

| Module | Role |
|---|---|
| `span_staged_terms` | The vocabulary of one release (entity, item, row, the two measures and their unit words, day, status, area noun, flag, parent day, parent amount, region noun, state, area and region names), numbers, written days, and the split into sentences with their stage markers ("Step 2", "2)", "first", "then", "finally"). |
| `span_staged_match` | A small pattern language over tokens with backtracking; a rule returns every way it reads a run. |
| `span_staged_grammar` | The closed grammar. A sentence is read only as a whole; a word outside the release terms and the closed words stops it. |
| `span_staged_spec` | `Rows` (a conjunction of row conditions), `Spec` (scope, grouping, quantity, bounds, result), `assemble`, and `agrees` for clarifications. |
| `span_staged_plan` | Lowers a `Spec` to the typed plan language; adds the day literal. |
| `span_staged` | `read(question, release)`: the stages above, cached; returns `none`, `refused` with a reason, or `plan`. |
| `span_staged_gaps` | Missing facts as noun phrases. |
| `span_staged_eval` | For tests only: a direct Python evaluation of a `Spec`, and the admitted statement run in SQLite. |

### What A Sentence Can State

| Act | Examples of wording | Effect |
|---|---|---|
| scope | "Looking only at checks made from 5 January 2024 to 20 January 2024, both days included", "take the Customs hold scans", "drop the ones marked for manual review" | Row conditions for the whole calculation: states, the flag, areas, parent regions, a day window, bounds on a measure. |
| define | "for each station, add up adjustment_cents over all its checks", "count, for each network, the stations with at least one Passed check there", "days from its first to its last Drift check_day", "days from its request day to its first Completed operation day" | The quantity per entity, per area or per parent region. |
| keep | "keep the stations whose sum is strictly above 2000 cents", "discard every route with fewer than 2 such scans", "only routes with Returned scans on two or more different days qualify" | A bound on the quantity; entities that fail it leave. |
| ask | "among the kept stations, how many Leak checks are there", "how many of the kept routes have at least one flagged scan", "what is the largest of these numbers", "the difference between the highest and the lowest of these counts" | The one number. |
| note | "credits are negative and lower the sum", "count every check row", "count each work order once", "10 itself counts", "answer 0 if no station is kept", "include every network, with 0 when it has none", "return a single integer", "ties do not matter here" | Nothing, when it agrees with the plan; a refusal when it does not. |

Stages add up in the order written. A row noun after "such" or "those" means the rows of the quantity defined last. An entity noun after "those", or with "that remain", means the kept entities. An answer about rows after a keeping stage must name the kept entities, or it is refused, because "how many Leak checks are there" after a stage may mean all of them.

### Decisions On Wording

- "from A to B" and "A through B" include both days. "between A and B" is read only with its ends stated ("inclusive at both ends", "both days excluded"); without that it is refused. "since" and "until" are not read.
- A stated inclusion on a strict bound ("strictly above 2000 (2000 itself counts)"), or the reverse, is refused. So is "both days included" on "after ... before ...".
- A spread over areas or regions always counts every permitted area or region, with zero for one that has no row. The plan compares the number of groups found with the number the release permits.
- A one-word state, area or region name needs its capital letter, except a state written directly before the item noun or the day field.
- A unit after a bound must be the unit of the bounded quantity ("above 2000 readings" on a sum of cents is refused).
- A parent without a detail row has a count and a sum of 0 and is kept by a bound that 0 passes.

### What Is Refused

A question has no plan when any sentence has no reading, when stage markers are out of order, when the acts do not assemble (a keeping stage without a quantity, an answer before the stage it names, a second quantity or a second answer, a spread without a grouping by area or region, a parent quantity on a release without a parent), when a clarification contradicts the calculation, when two readings of the sentences give different plans, or when the plan fails the compiler, the screen or the admission. The reason is in `span_path.audit(...)["staged"]`.

### Place On The Span Path

`span_path._plan` asks the staged reader only where the earlier wires and the composed frame offer no checked plan. A read question is offered as one bounded choice and the skip; the choice is decided by the transport checks of every bounded choice and then by `portable_admission.assess` on the plan's own statement. A question the staged reader reads in part offers no calculation. A place outside the release, an owner's context ("for our audit") and a relative period ("last month") are never read: they keep their refusal. A sentence about ties, which the earlier wires refuse unread, is accepted only when the staged reader reads it and finds it in agreement with the plan. An earlier checked plan or choice is kept as it is.

No public call raises. Where an earlier wire raises (a place outside the release, wording the shared request builder refuses), `request` offers only the skip, `decide` returns a decision without a statement, and `program` returns None.

### Missing Facts As Noun Phrases

The earlier readers name candidates for a missing fact: unread runs of the question (`span_gaps`) and the names of an earlier abstain wire. `span_staged_gaps.names` turns the candidates into what may be offered:

- A candidate of several words that names something is offered as it is ("quality rating").
- A candidate that is one word of a noun phrase of the question is replaced by the phrase: "older" and "years" become "instruments older than five years".
- Any other candidate is offered unless it names nothing: words about the answer or the table ("table", "row", "integer", "answer", "sign", "corrections", "repeated"), units ("grams", "square", "hours"), months, frequent verbs ("went", "weighs"), words of degree ("far apart"), superlatives, "-ing" forms, release terms and closed grammar words ("keep", "strictly"), and one word that only opens a sentence (an instruction such as "Group ...").

A noun phrase follows a preposition, a determiner or a verb of having, starts at a word that neither the release nor the closed grammar knows, and runs to the last such word, keeping the small words in between. A noun phrase is never offered on its own: with no candidate there is no name.

Every missing branch of the span path is a list of these names: on its own requests, and on a reused earlier request, where a free name is replaced by the list. A list that does not change leaves the earlier request as it is. A reply that names anything else is invalid. With no name the request offers only the skip.

### What The Plan Language Can And Cannot Express

The released plan language already states every class the staged reader covers: a staged selection (group by entity, filter, then a second aggregate folded into the grouping), row bounds, a spread with zero for empty areas (by the count of groups), calendar spans (minimum and maximum day per entity and a day difference), and parent and detail (the parent grain with a rollup of the details, so a parent without details is present).

One thing was missing and is added inside the trial package only: a calendar day as a literal. `span_staged_plan` adds the expression `["date", "YYYY-MM-DD"]`, compiled to a typed `DATE` literal, for event releases and for both grains of a related release. The statement passes `portable_admission.screen` and `assess`.

Not expressible yet, and therefore refused:

- A result that is not one integer: "which network has the most", a list, a ratio or an average.
- A second level of grouping: a spread over areas of a quantity that itself needs a keeping stage per entity (the plan has six steps and one grouping key per step, and the zero for an empty area needs the group count of the last grouping).
- A bound that compares two quantities of the same entity ("more Drift than Leak checks") in a staged question, a bound on a day ("first check before 5 January"), and a window relative to another row.
- A disjunction of conditions on different fields ("Drift or flagged"); only a choice of states is read.
- The largest or smallest of two values in one row (there is no greatest or least); the zero for an empty area is written with a conditional instead.
- More than about eight outputs per step and 240 nodes per plan.

### The Lenient Reader (`span_evidence_lenient`; For Measurement Only)

The strict reader refuses a clarification that holds one word it does not know. The lenient reader is a separate entry point with the same public calls (`span_evidence_lenient_path`); no flag on the strict calls selects it and nothing calls it. It reads every question the strict reader settles the same way. A question the strict reader refuses is read again with one more rule: a clause is accepted as a clarification, unknown ordinary words included, when all of this holds.

```mermaid
flowchart TD
    Q[Question] --> S{Strict reader}
    S -- offered or none --> SAME[The strict outcome]
    S -- refused --> U[Each clause the strict reader does not read]
    U --> H{A word of the closed list HAZARDS?}
    H -- yes --> NO[Not a clarification: its words stay residual]
    H -- no --> T{A word that marks a clarification topic?}
    T -- no --> NO
    T -- yes --> C{Read alone: an unknown word, and no grouping, extreme, difference or order of its own?}
    C -- no --> NO
    C -- yes --> F[Note free: its values, numbers and fields]
    F --> A{Every value, number and field is one the plan uses?}
    A -- no --> R[Question refused]
    A -- yes --> K[Plan kept: what the clause says is not checked]
```

`HAZARDS` holds negations and exceptions, words that leave something out or merge rows, and words of degree, fraction, order, comparison, selection and arithmetic. What an accepted clause says is not checked: the reader assumes it restates the plan. `tests/test_span_evidence_lenient.py` holds three clauses where that is false and the figure is wrong: "Signed amounts are flipped throughout" (the signed sum is given, the opposite is asked), "Credits are zeroed" (the signed sum is given, the sum without credits is asked), "Repeated rows are deduplicated by station" (the rows are counted, the stations are asked). The strict reader refuses all three.

### Tests And Measured Reach

`tests/test_span_evidence_reader.py` checks the reader: figures on rows, order independence, refused mutations (a contradicting clarification, a second state, a place outside the release, a relative period), a swapped bound giving another figure, the cases with two plans. `tests/test_span_evidence_path.py` checks the public calls. `tests/test_span_evidence_clauses.py` checks the clause reader and its plans, every figure computed from the rows: for each topic, two plans that give different figures on the same rows, with clauses that are true of one and false of the other, clauses turned round, clauses the reader does not understand, the top group with both sides of a tie, the pause, the same plans on a release with a parent table, and absent facts. `tests/test_span_evidence_forms.py` checks each structural form on a plan it is true of and on a plan it is false of, a form with a word outside its structure (refused), the plan shapes Versus, Place keep, Top by a sum, the difference of two states and the parent amount per region on rows that tell the plans apart, and missing facts on both sides: seven calculations the family cannot express name no fact, four conditions the release cannot supply name one. `tests/test_span_evidence_lenient.py` checks what the lenient reader accepts, what it still refuses, the three wrong figures and its path.

`tests/test_span_evidence_breadth.py` holds seven sets of five questions per author, word for word as independent authors wrote them from the released facts in plain words and one brief; no author saw the reader or another question. For every offered question another independent author wrote a plain SQLite query from the question and the table layout; the query and the offered statement run on the same generated rows (an empty population, random populations, rows outside the permitted places, rows on and beside every number and day of the query, and days through a year the query names). The four calculations of each author are counted; the fifth question needs an absent fact and must offer no calculation. Both readers are run on every set.

| Set | Releases | When Written | Strict: Exact, Refused, Wrong | Lenient: Exact, Refused, Wrong | Absent Fact Named | Calculations Offered A Missing Fact |
|---|---|---|---|---|---|---|
| A (12) | Textile, maintenance, weather | Before the reader; a development set | 11, 1, 0 | 11, 1, 0 | 3 of 3 | 0 |
| B (12) | Room inspections, container movements with shipments, textile | A development set (single run: 1 of 12) | 8, 4, 0 | 8, 4, 0 | 3 of 3 | 0 |
| C (12) | Room inspections, container movements with shipments, weather | A development set (single run: 3 of 12) | 10, 2, 0 | 10, 2, 0 | 3 of 3 | 0 |
| D (12) | Lab tests, service visits with contracts, room inspections | A development set (single run: 0 of 12) | 7, 5, 0 | 7, 5, 0 | 1 of 3 | 0 |
| E (12) | Lab tests, service visits with contracts, parcel scans | A development set (single run: 3 of 12) | 10, 2, 0 | 10, 2, 0 | 1 of 3 | 0 |
| F (24), single run | Textile, maintenance, weather; two authors each | After the widening on Sets B to E; no change for the run | 1, 23, 0 | 1, 23, 0 | 4 of 6 | 5 |
| F (24), after widening | The same | The reader was widened on what the single run showed | 6, 18, 0 | 6, 18, 0 | 4 of 6 | 0 |
| G (12), single run | Book loans, equipment hires with hire agreements, textile | After that widening; no change to how a question is read | 1, 11, 0 | 1, 11, 0 | 3 of 3 | 0 |

No question is offered several plans. Every offered plan is exact on every population. The single runs of Sets F and G are the measures on wording the reader was not written beside: 1 of 24 and 1 of 12, for the strict and the lenient reader alike. The tests assert every row but the single run of Set F, which was measured once and is recorded here. After the single run of Set G one rule of `span_evidence_facts` was changed (a verb form that a number follows stays a fact: "aged 65"); it changes no outcome and no phrase of Set G.

The lenient reader offers no question of the seven sets that the strict reader refuses. The clauses that refuse a question of these sets hold a condition, a second number, a comparison or a word of the closed list, which the lenient rule does not accept either; or the question needs a plan the family does not have.

The widening after the single run of Set F: "where" after a comma before a field of the rows; "in whole cents"; a clarification with a bracketed remark inside it; "never qualify" as left out, which agrees with a count of the entities of the matching rows; the day field named as what decides the weekday; "ended with" as a general verb; the noun of a marker behind its name; and four rules of missing facts (a verb form alone, an ordinal, a superlative and a hyphenated word of the reader name no fact).

What refuses the calculations of Sets F and G that stay refused, read by hand: a plan the family does not have (the second largest group and its lead, an average and the entities above it, days without rows, a group chosen by an average, days from a request to the first Completed row) in about one question in three; and wording in the others: a clarification with a second number or a condition ("500 counts, 499 does not", "credits fall below the threshold, so they are left out"), a window stated twice ("in March 2026, from 1 March to 31 March inclusive", "for the whole of calendar year 2025 (1 January to 31 December, both included)"), verbs the reader does not hold ("went through", "came back", "borrowed", "renewed at least 2 times"), and a spread asked as "how many more did the network with the most have than the network with the fewest".

### Limits Of The Reader

- Reach on new wording stays low: 1 of 24 and 1 of 12 on the two latest single runs, after 0 of 12 and 3 of 12 on the two before. Each widening raises the development sets (Sets B to E from 24 to 35 of 48 offered) and does not raise the next single run. Each new set shows clarification forms, verbs and plan shapes the reader has not met.
- The lenient rule adds nothing on the seven sets and gives wrong figures on clauses written against it. Unknown ordinary words inside a clarification are not what refuses these questions.
- The strict reader tolerates no unknown word in a clarification, the condition of an empty-set rule included, so its reach is bounded by the words its topics and forms read.
- A clarification is only checked against the plan. One that changes the calculation refuses the question; it never changes the plan.
- A statement about a state the plan does not restrict ("include cancelled tests") agrees; the same words with "only" are not read as this statement and stay residual.
- The absent-fact phrase is a phrase of the question, not a judgement of what is missing. On Sets D and E it names the author's fact once in three; on two questions of Set F and two of Sets D and E it names nothing, and the question is offered what the span path offers. "due" stands for a due date on one question of Set G.
- The rules that keep a calculation from being offered a missing fact are closed lists of calculation words and endings. They hold on the seven sets; a calculation word outside them can still be named as a fact.
- The reader offers several plans only up to three with different renderings. In the seven sets it never did; the unit tests hold the cases where it does.
- Number words are read to twenty; dates are ISO days, "5 January 2024" and "January 5, 2024".

## Evidence Reader (`span_evidence`; Implemented, Opt-In)

The evidence reader reads a question from what it contains and not from the shape of its sentences. It has no sentence pattern and no word order: the same items in another order give the same plan. It is reached only through `span_evidence_path`, which nothing calls unless it is chosen instead of `span_path`.

```mermaid
flowchart TD
    Q[Question] --> L[span_evidence_terms: tokens, units, bracketed remarks, comma clauses]
    L --> N{span_evidence_clauses, span_evidence_forms, span_evidence_notes: is the unit a clarification?}
    N -- yes --> C[Clarifications]
    N -- no --> M[Main content]
    M --> I[span_evidence_items: conditions, bounds, heads, cues]
    I --> R{Any residual word?}
    R -- yes --> X[Refused: residual; span_evidence_facts names the phrases that may be absent data]
    R -- no --> P[span_evidence_plans: every plan of the closed family the items allow]
    P --> A{Each clarification agrees with the plan?}
    C --> A
    A -- no plan left --> X2[Refused: contradicting clarification or no plan]
    A -- plans --> V[Lower, compile, screen, admit]
    V --> O{How many plans, how do they read?}
    O -- one --> S[Single: one choice and the skip]
    O -- two or three, renderings differ --> SV[Several: that many choices and the skip]
    O -- more, or equal renderings --> X3[Refused: ambiguous]
```

### Modules

| Module | Holds |
|---|---|
| `span_evidence_terms` | Tokens on top of the staged lexer: shared-year day ranges, row identifiers, field names as measures (and the verb of a field word: "invoiced"), weekdays, month, quarter and year windows; quotation marks dropped and a hyphenated term of the release written with spaces; the cut of a question into sentences, bracketed remarks and comma clauses. |
| `span_evidence_clauses` | The clause reader: a clarification read as one unit with a topic and one polarity (see Clarifications), and the rule that breaks a tie. |
| `span_evidence_forms` | Clarifications read by their structure where the clause reader reads nothing: the empty-set rule, a group without rows given a value, the place that makes a difference negative, an open dimension, two level quantities, the day field that decides the weekday; the phrases written inside the question ("as a single integer", "exactly as stored", "of any kind"); the cut of a tail of clarifications from a clause of main content. |
| `span_evidence_notes` | The closed vocabularies of the clarification families, used where the clause reader and the forms read nothing, and `agrees(note, view)`. |
| `span_evidence_items` | The scan of the main content into conditions, bounds, heads and cues; the list of general words; the residual words and their positions. |
| `span_evidence_plans` | The plan family, its lowering to the typed plan language, the view a clarification is checked against, and the one-line rendering. |
| `span_evidence_facts` | The noun phrases among the residual words of a refused question that may name absent data. |
| `span_evidence` | `read(question, release)`: the stages `single`, `several`, `refused`, `none`; a refused question carries its `facts`. |
| `span_evidence_path` | The opt-in public calls `kind`, `request`, `decide`, `program`, `audit`. |
| `span_evidence_lenient` | The lenient reading of clarifications, for measurement only: `read(question, release)`, the closed lists `HAZARDS` and `TOPICS`. |
| `span_evidence_lenient_path` | The same five public calls with the lenient reader behind them. Nothing calls it. |

### The Residual Word Rule

Every word of the main content is accounted for. A word is evidence (a state, a place, a number with its comparison, a field, a noun of the release, a cue), or it stands in the closed list `GENERAL`, or it is residual. One residual word refuses the question. `GENERAL` holds only words that cannot change a calculation: articles, prepositions, forms of "be", "have" and "do", polite instruction verbs, verbs that only say that a row exists or was recorded, and the verb of the row noun itself ("treat" beside "dye treatment"). Words of order, time, repetition, comparison, quantification, negation and arithmetic are never general: each is a cue a plan must use, or it is residual. "alternating", "median", "average", "share", "both", "only", "after", "busiest" and "or" between two fields refuse.

Three things are local and nothing else: a comparison stands beside its number, a negation word stands before what it negates, and a condition written inside a bound belongs to that bound.

Conditions are read in the forms authors write them: "where X is true", "with X = true", "X set to yes", "not marked as X", "greater than or equal to N", "strictly greater than N", "N or more", "at or above N", "from D up to and including D2", "whose total is negative". A stated limit ("The limit is 500 cents") is a bound only when a later condition points to it ("under this limit"); a limit nothing points to is residual. "at least one X but never Y" and "no Y" are two bounds on one entity: a count of X of 1 or more and a count of Y of 0.

### Clarifications

A sentence, a bracketed remark or a comma clause is a clarification when the clause reader or, failing that, the closed vocabulary of one family reads it. Clarifications joined by "and" or a comma in one clause are read when every part is one. A clarification never adds to a plan: it must agree with the plan, or the question is refused.

```mermaid
flowchart TD
    U[Sentence, remark or comma clause] --> C{Clause reader: no new content, one topic, one polarity}
    C -- read --> N[Note: topic and polarity]
    C -- not read --> V{Closed vocabulary of one family, no word that turns it round}
    V -- read --> N
    V -- not read --> M[Main content: its unknown words are residual]
    N --> A{Agrees with the plan}
    A -- yes --> K[Plan kept]
    A -- no --> R[Question refused]
    M --> R2[Residual word refuses the question]
```

The clause reader (`span_evidence_clauses`) reads a clause as one unit. It is a clarification when three things hold:

1. It adds no content. It names no place, date or weekday of its own and no number other than the one its topic speaks of. Every word is a plain word (an article, a preposition, an auxiliary, a pronoun, a conjunction) or a word its topic reads. No unknown word is tolerated: an adverb can turn a statement into another one ("credits partly reduce the total") and a participle can restrict a noun ("credits issued recently"), and the reader cannot tell such a word from a harmless one. Tolerating up to three unknown words in fixed positions was tried and removed, because it read those two clauses as agreeing. The single run of Set E was made with that tolerance; without it Set E reads the same (the same three questions offered, the same nine refused). Four questions of Sets B and D had been read through it; what they need is read as topic words instead: "credit notes" as credits, the verb of a row noun of the clause ("inspected" beside "inspection"), "appears", "recorded", "say" and "matches" in an empty-set clause, and "because" as a plain word.
2. It speaks of one topic: the sign of amounts, repeated rows, a value on a bound, ties, an empty set, the form of the answer, or the sign of a difference.
3. It has one polarity. A negation word directly before a polarity word (over an auxiliary) turns it round ("not left out" takes part; "never counted twice" counts once). A negation the reader cannot attach, two polarities in one clause, or a condition inside the clause mean the clause is not read.

The closed vocabularies of `span_evidence_notes` read what the clause reader does not. The vocabularies of repeats and of ties do not read a word that turns a statement round ("not", "never", "only", "both", "merged"); a clause with such a word is left to the clause reader alone.

| Topic | States | Agrees When |
|---|---|---|
| `sign` | Amounts below zero take part and lower a total | The plan sums the amounts signed and has no bound on each row that shuts amounts below zero out |
| `sign_out` | Amounts below zero are left out | The plan has a bound on each row that lets no amount below zero through |
| `repeat` | Each row counts; or an entity counts once | The plan counts or sums rows; or the plan counts each entity once |
| `edge`, `edge_all`, `edge_days` | A value exactly on a bound counts or does not; every comparison is strict or inclusive; both days of a window are included | The plan has that number with that comparison; every bound of the plan is of that kind; the window is closed on both ends |
| `ties` | A tie changes nothing; a shared extreme is used as it is; a level result is 0; a tie is broken by the name in alphabetical order or by the smallest or largest identifier | The plan is no top group; the plan takes an extreme; the plan is a difference; the plan is a top group with that same rule |
| `empty`, `empty_out` | Nothing matches gives 0, a group without rows counts 0; a group without rows is left out | The plan gives 0 on nothing and fills that group with 0; the plan leaves that group out |
| `restates` | A bound restated inside an empty-set clause ("if no station has a total below 0") | The plan has that bound |
| `format`, `format_floor` | The answer is a whole number of a unit; the answer is never below zero | The plan reports that unit; the plan counts |
| `negative` | The result may be below zero; it is below zero when the named place has more | The plan can go below zero; the plan subtracts that place |
| `state_in` | Rows in a named state take part ("include cancelled tests") | The plan names no state, or names that one too |
| `aside` | A remark of at most three words that only names amounts below zero ("(negative fees)") | Always: it states nothing |
| `currency` | An amount is given in major units | The bound in cents equals it |

The forms of `span_evidence_forms` read a clause by its structure. An unknown word outside the one place a form leaves open refuses the question, as in the clause reader.

| Form | Reads | Agrees When |
|---|---|---|
| `void` | An opener (if, when, where, whenever, should), a condition that says nothing is there ("no check qualifies", "nothing matches", "there are none", "fewer than two networks have checks") and a consequent that is 0, in either order. The condition holds only words of absence, plain words, terms of the release and a closed list of words that say something is there, matches or is level; every release value and number in it must be the plan's own; an unknown word ("if no check is urgent") or a word that turns or weakens a statement ("except", "only", "roughly") leaves the clause unread | The plan gives 0 on nothing. A difference of two is named with both of its values or neither. A plan with a bound that zero meets is spoken of without any value. "Fewer than two" agrees only with a spread over the groups that have rows, or a span |
| `fill` | "A wing with no 2025 inspections counts as 0 cents" | The plan groups by that noun and fills a group without rows with 0; the year is a window of the plan |
| `negative` | "If Marsh recorded more, give a negative number" | The plan is a difference and subtracts that place |
| `scope` | A dimension left open: "of any kind", "whatever their diagnosis code", "regardless of reading count", "over all days" | The plan puts no condition on that dimension |
| `level` | Two compared quantities that are level count or do not: "equal numbers of Abnormal and Normal results do not count" | The comparison of the two quantities is strict, or is not |
| `unit` | A unit stated inside the question: "in cents", "in whole cents" | The plan reports that unit or sums that field |
| `aside` | "Use the check_day date to decide the weekday" | Always: every plan reads the day field of the rows |

Inside a clause of main content these phrases are taken out and checked the same way: "as a single integer", "as a whole number of visits", "as a non-negative integer" (true of a count, a number of days and a largest minus a smallest only), "exactly as stored", "signed" before a field or "amounts", "of any kind". A clause of main content is cut before the first connective behind which everything is a clarification ("..., and answer 0 if none did"); a cut at "and" before a value of the release is not made, because that joins a condition. A clarification with a bracketed remark inside it is read as one clause ("credits (negative amounts) reduce the total").

An empty-set clarification that names one side of a difference ("if Marsh has none, answer 0") or a value beside a bound that zero meets ("if no station has a Leak check, the answer is 0" beside "never a Leak check") is false of the plan on some rows and refuses the question, in the clause reader as in the forms.

A release value named in a clarification must be a value of the plan. A statement no plan can make true ("treat negative amounts as positive", "credits count double", "round to the nearest hundred", "an empty result is an error") is not read: its words are residual and the question is refused.

### The Plan Family

The family is closed. Each plan is lowered to the typed plan language and compiled, screened and admitted exactly as every other plan.

| Shape | Computes |
|---|---|
| Scalar | A count of rows, entities or days, or a signed sum, under conditions |
| Keep | Entities kept by one or two bounds on a count, a sum, a number of days or the parent amount, a count of 0 included ("never Y"); then their number, or a count or sum over their rows |
| Versus | Entities kept by a comparison of two of their own quantities: more or fewer rows of one state than of another, or a total against the amount of their parent; alone or beside one other bound; then their number |
| Place keep | Places kept by a bound on their total; then a count or a sum over the rows of the kept places. Places kept by a bound on their count of rows of one state are not read |
| Peak | The largest or smallest count or sum per entity, per place, per parent region or per day; across parent regions also of the parent amount, each parent once |
| Spread | The largest minus the smallest count or sum across places, parent regions or entities; across parent regions also of the parent amount, each parent once |
| Span | Days from the first to the last row, overall or the extreme per entity; for a related release also from the parent's day |
| Gap | The quantity of one named place minus that of another; or the count of one state minus that of another. The candidate reader also lists the same difference without its sign (the larger minus the smaller); "as a positive whole number" keeps that one, "give a negative number" the signed one |
| Lead | The largest count of rows or entities of one place minus the second largest, 0 when two places share the largest, every permitted place taking part with 0 when it has no row ("how many more than the network with the second most", "its lead over the dye house in second place") |
| Place count | The number of places with a bounded quantity |
| Top | The one place or entity with the largest count of rows, or with the largest or smallest signed sum, a tie broken by the stated rule; then a count or a signed sum over its rows |
| Pause | The longest gap in days between two consecutive days with a matching row, per entity and then the largest across entities, or over all rows |

Where the words leave two plans open, both are produced: a bound on a field is a bound on each row or on the entity's total; a place or an entity without a matching row takes part with 0 or takes no part; a condition between two stages belongs to either. A clarification that settles it leaves one. An extreme of a field without a word of totalling ("the largest reading count of any station") is refused, because the largest single row is not in the family.

The top group is lowered as a count per group, the largest count over all groups as a window, the smallest or largest name or identifier among the groups that hold it as a second window, a filter on that one group, and the sum of its quantity. Four limits keep it exact, and each refuses the question when it does not hold: the question states one rule for ties and the plan states the same one (a place by its name in alphabetical order, an entity by its smallest or largest identifier); the ranking is the largest count of rows, or the largest or smallest signed sum; a group ranked by a sum takes part only when it has a row the sum reads, so a group without rows is never the smallest; the rows of the quantity are rows the ranking counts too, so a ranking without any row gives 0 whichever group a tie among empty groups would choose; the names of the permitted places are ASCII and sort the same by code point and without case, because the plan language orders text by code point.

The pause is lowered as the day of the previous row (`lag` over the days, per entity when one is named), the days between the two, and the largest of them. Only the longest gap is in the family: the shortest and the average are refused.

The comparison of two quantities is lowered as one row per entity with both quantities and a filter that compares the two outputs. Two counts or sums over no rows are level, so a strict comparison drops an entity without rows; against the amount of its parent an entity without rows takes part with 0, and a clarification that leaves it out refuses the question. Places kept by a bound are lowered as the quantity per place, a filter on it, and the asked quantity over the rows of the places that pass.

On a release with a parent table, a day condition directly behind the parent's own day ("work orders requested on a Saturday between 1 January and 31 March", "with a request day in March 2025") is a condition on that day: `Rows.opened` and `Rows.opened_weekdays` of `span_staged_spec` carry it, always in the scope of the plan, never inside one quantity. It is lowered as a test on `opened`, on the detail rows where the plan reads them and on the parents where it counts or keeps parents; a top group and a span of parent days with such a condition are not lowered.

Weekday conditions use the released `weekday` expression. `Rows.weekdays` of `span_staged_spec` carries them, `span_staged_plan` writes one day as an equality, a run of days as two bounds and any other set as exclusions, and `span_staged_eval` evaluates them.

### What The Family Cannot Express

- The number of calendar days of a window without any row ("on how many days of 2024 was there no visit"): the plan language has the days that hold rows, not the days of the calendar. Two of the six calendar questions of Sets D and E ask for it.
- A comparison of two sums of different fields of one entity, or of a quantity against an average of the same quantity over the entities ("how many batches have a total strictly above that average").
- The second largest group of a sum, and the lead of the largest over it; any rank beyond the second.
- Anything on "the latest day of each entity" other than the span: the state on that day, an earlier row of another state.
- A group chosen by the smallest count, by an average, or by a count of other rows than its quantity; the entity with the earliest parent day and a tie-break.
- A parent region chosen or kept by a quantity, then a quantity over its entities; entities kept by a bound, then a quantity grouped by place.
- Days from the parent's day to the first row of one state, per entity.
- The shortest or the average gap between consecutive days; a longest run of days.
- The largest or smallest value of a single row, an average, a median, a share, a percentage, a rounding.
- A window relative to another row or to today; working days.
- The largest or smallest of a signed quantity across parent regions when no clarification gives the empty region its value.
- A result that is not one integer.

### Absent Facts

A refused question may ask for data the release does not hold. A fact is named only where a condition or a quantity has nothing released behind it; the residual words of a calculation the family cannot express name nothing, and such a question is offered the skip alone. A word is new when neither it nor its stem is a word of the release (its nouns, its field names other than the free-text note, its states and places), a word of the reader, or a word that only speaks of how a calculation is done ("sort", "kind", "matching", "row", an ordinal, a superlative); a word directly behind a state or a place is another name for the rows ("Abnormal findings"); one verb form alone is no fact unless a number follows it ("aged 65"). `span_evidence_facts` turns the residual words into the phrases that may name it: residual words that stand together (with only small words or a number between them) are one run; words of the reader's own vocabulary, numbers and calendar words are cut from both ends, a unit staying in front of "of" ("litres of water"); a run is a fact only when one of its words is new and stands where a noun stands (after an article, a preposition or a verb of having, or directly before or after a noun of the release); one new word directly before a noun of the release is offered with that noun ("suite rooms"). Words of a clarification are never residual, so they are never facts; and a sentence that does not ask and holds a word of a clarification topic speaks of how the calculation is done, so its words are never facts either.

`span_evidence_path` offers these phrases, and nothing else, through the missing branch of `span_path` (the phrases as the `missing` enum, and the skip). A reply that names one is the outcome `gap`; it computes nothing. Where the reader names no phrase, the outcome is that of `span_path`.

### Place On The Path

`span_evidence_path` keeps every outcome of `span_path` where that path offers a checked plan or a checked choice, where a place is outside the release, and where the question holds an owner's context or a relative period. Elsewhere, when the reader has plans, they are one bounded choice (each option carries its one-line rendering) and the skip; a reply is decided as every staged choice is. When the reader refuses and names absent facts, they are the missing branch and the skip. When it refuses and names none, the outcome is that of `span_path`.

### Tests And Measured Reach

`tests/test_span_evidence_reader.py` checks the reader: figures on rows, order independence, refused mutations (a contradicting clarification, a second state, a place outside the release, a relative period), a swapped bound giving another figure, the cases with two plans. `tests/test_span_evidence_path.py` checks the public calls. `tests/test_span_evidence_clauses.py` checks the clause reader and the new plans, every figure computed from the rows: for each topic, two plans that give different figures on the same rows, with clauses that are true of one and false of the other (25 that keep the plan, 25 that offer nothing), 15 pairs of a clause and the same clause turned round (the turned clause never keeps the plan of the plain one), 15 clauses the reader does not understand and 10 clauses with one unknown word that turns the statement or restricts its noun (all refused), conditions written as clauses, the top group with both sides of a tie, the pause, the stage "one state and never another", the same plans on a release with a parent table, and absent facts.

`tests/test_span_evidence_breadth.py` holds five sets of five questions per release, word for word as independent authors wrote them from the released facts in plain words and one brief; no author saw the reader or another question. For every offered question another independent author wrote a plain SQLite query from the question and the table layout; the query and the offered statement run on the same generated rows (an empty population, random populations, rows outside the permitted places, rows on and beside every number and day of the query). The four calculations of each release are counted; the fifth question needs an absent fact and must offer no calculation. The last column counts the absent-fact questions where a phrase the reader offers names the fact the question lacks, judged by reading both.

| Set | Releases | When Written | One Plan | Several | Refused | Wrong | Absent Fact Named | Before Clause Reading: One Plan, Absent Fact |
|---|---|---|---|---|---|---|---|---|
| A (12) | Textile, maintenance, weather | Before the reader; a development set | 11 | 0 | 1 | 0 | 3 of 3 | 11, 0 of 3 |
| B (12) | Room inspections, container movements with shipments, textile | A development set (single run: 1 of 12) | 8 | 0 | 4 | 0 | 3 of 3 | 5, 0 of 3 |
| C (12) | Room inspections, container movements with shipments, weather | A development set (single run: 3 of 12) | 8 | 0 | 4 | 0 | 3 of 3 | 3, 0 of 3 |
| D (12), single run | Lab tests, service visits with contracts, room inspections | After the clause reader was frozen; no change for the run | 0 | 0 | 12 | 0 | 1 of 3 | Not measured |
| D (12), after widening | The same | The reader was widened on what the single run showed | 5 | 0 | 7 | 0 | 1 of 3 | Not measured |
| E (12), single run | Lab tests, service visits with contracts, parcel scans | After that widening; no change for the run; the same after the tolerance of unknown words was removed | 3 | 0 | 9 | 0 | 1 of 3 | Not measured |

Every offered plan is exact on every population. The single runs of Sets D and E are the measures on wording the reader was not written beside: 0 of 12 and 3 of 12. The tests assert every row but the single run of Set D, which was measured once and is recorded here. In the single run of Set D the reader also named a phrase as a missing fact on four calculations that lack no fact ("leap", "started", "recheck-needed marker"); after the widening it names none on Set D, and on one calculation of Set E ("refunded tests").

The widening after the single run of Set D: a `sign_out` clause agrees with any bound on each row that lets no amount below zero through; a remark that only names amounts below zero states nothing; "include" with a state; "exceed" and "how many cents higher ... than" as a difference; the verb of a field word; verbs of recording as general words; quotation marks and hyphens around a term of the release; a level result stated as 0; "that year" inside an empty-set clause; calendar words are no facts.

Of the 24 calculations of Sets B to E that stay refused, 22 are refused by residual words and 2 because no plan fits. The words that refuse most often: "if" (9 questions), "0" (7), "not" (5), "negative" (5), "more" (4), "once" (4), then "distinct", "share", "year", "equal" (3 each). They come from clarifications that hold a condition or a second number ("if Hillcrest had more, give a negative number", "a refund is not more than 5,000, so it does not count", "counting every row, cancelled ones included"), from a clarification joined to a tie-break ("if two shipments share that day, use the one with the smaller shipment_id"), and from the plans the family lacks, whose own words are then residual ("more Abnormal results than Normal results", "strictly greater than their own annual fee", "a leap year with 366 days").

### Limits Of The Reader

- Reach on new wording stays low: 0 of 12 and 3 of 12 on the two single runs. Reading clarifications as clauses raised the development sets (B from 5 to 8, C from 3 to 8) and did not raise the reach on unseen wording above what the closed vocabularies had on Set C (3 of 12). Each new set shows clarification forms and plan shapes the reader has not met.
- The clause reader tolerates no unknown word, so its reach is bounded by the words its topics read: what it adds to the closed vocabularies is structure (one polarity, a negation that turns it round, a restated bound, a tie rule), not open wording. The closed vocabularies of `span_evidence_notes` still read a clause the clause reader does not; apart from the words that turn a repeat or a tie round they do not read polarity. The clauses of `tests/test_span_evidence_clauses.py` and the five sets give no wrong figure; they do not prove there is none.
- A clarification is only checked against the plan. One that changes the calculation refuses the question; it never changes the plan.
- A statement about a state the plan does not restrict ("include cancelled tests") agrees; the same words with "only" are not read as this statement and stay residual.
- Read by hand, about half of the refused calculations of Sets D and E need a plan the family does not have (days without rows, two quantities of one entity compared, the latest day of an entity, places kept by a total); the others have a plan and are refused on their wording.
- The absent-fact phrase is a phrase of the question, not a judgement of what is missing. On Sets D and E it named the author's fact once in three; it offered "aged", "fifth", "cost" and "scanned" where the fact was an age, a floor, a running cost and a calendar of working days.
- The reader offers several plans only up to three with different renderings. In the five sets it never did; the unit tests hold the cases where it does.
- Number words are read to twenty, dates as ISO days, "5 January 2024" and "January 5, 2024"; "calendar year 2025" is not read in every position while "in 2025" is.

## Candidate Reader (`span_evidence_choice`; For Measurement Only)

The candidate reader measures a different division of labour. The platform lists the few plans of the evidence family that fit the hard evidence of a question; a small language model, in its one call, would pick one rendered plan or skip. No model is called here: this reader measures the list, not the picker. It is reached only through `span_evidence_choice_path`, which nothing calls.

A small model picks well among rendered plans but does not notice a list that is wrong as a whole: measured by QA with one live call per question, it chose the correct plan every time one was listed, and it also accepted a list that held only one wrong plan (rows that "do not carry" a marker, listed as rows that carry it). So the list is safe by construction: no list is built by ignoring a word that can change what is asked.

```mermaid
flowchart TD
    Q[Question] --> S{Strict reader}
    S -- single or several --> SAME[The same plans, rendered]
    S -- refused, absent facts named --> MISS[The missing branch, no plan]
    S -- refused, no fact --> C[Clauses of main content as the strict reader cuts them]
    C --> X[A worked example is left out; a restatement of days and a number said to count or not are read as statements about the plan]
    X --> R1[Reading 1: every clause]
    X --> R2[Reading 2: every clause but the unread ones]
    R1 --> G{Ignored words hold a word of meaning?}
    R2 --> G
    G -- yes --> NONE[That reading lists nothing]
    G -- no --> P[Every plan of the family: both ends of an unstated day window, every rule for an unstated tie, a difference of two with and without its sign]
    P --> SAFE{Impossible, or the row day where the parent's day is spoken of?}
    SAFE -- yes --> DROP[Dropped]
    SAFE -- no --> H{Uses every hard value?}
    H -- no --> DROP
    H -- yes --> N{Every clarification but repeats and signs agrees?}
    N -- no --> DROP
    N -- yes --> V[Lower, compile, screen, admit]
    V --> PR[Prefer the plans that the repeat and sign clarifications also agree with]
    PR --> M[Merge plans with the same typed plan or statement]
    M --> K{How many?}
    K -- none --> E[No candidate: what the evidence path makes of the question, each calculating branch under the guard, see Withheld Offers]
    K -- one to eight --> O[One bounded choice and the skip]
    K -- more than eight --> SK[The skip alone]
```

### Modules

| Module | Holds |
|---|---|
| `span_evidence_choice` | `read(question, release)`: the stages `none`, `missing`, `strict`, `candidates`, `over`, `empty`; the clauses of main content with their kind (`parts`), the hard evidence (`hard`), what a plan must use of it (`uses`) and whether it may be listed at all (`safe`); `MAX_CANDIDATES = 8`. |
| `span_evidence_guard` | The safety of the list: `meaning(word)`, `unread(residual, left_out)`, `restricting(tokens, positions, left_out)`, `parent_day(tokens, release)`, `child_day(spec)`, `impossible(spec)`. |
| `span_evidence_claims` | The claims reader: `read(question, release)` gives the typed claims of every clarification sentence read in full and the tokens it takes; `holds(claim, view)` checks one claim against one plan (see Claims Reader). `span_evidence_choice.claimed` marks the clauses it took. |
| `span_evidence_render` | `render(spec, release)`: one canonical English sentence per plan. |
| `span_evidence_choice_path` | The public calls `kind`, `request`, `decide`, `program`, `audit` with the candidate reader behind them; a list of several operator readings and a fallback that leaves a word unread are withheld (see Withheld Offers). Nothing calls it. |
| `span_evidence_fallback` | The guard of the fallback request: `calculating(body)`, `unread(question, release, body, listed)`, `withheld(question, release, body)`. |
| `span_evidence_missing` | The missing facts the candidate path may offer: `offered(question, release, names)`, `refused(phrase, question, release)`, `durations(question, release)` (see Missing Facts Of The Candidate Path). |
| `span_evidence_flagged_path` | The same public calls with flagged lists where the guard alone emptied the list (see Flagged Lists). Nothing calls it. |

### Safety Of The List

A reading of a question ignores two kinds of words: the residual words of its scan, and every word of a clause it leaves out (the unread clauses in the second reading, a worked example in both). One of these words refuses the reading, which then lists nothing:

| Class | Words |
|---|---|
| Polarity | not, no, never, without, except, excluding, other, besides, neither, nor, none, lack, fail, omit, skip, leave, ignore, disregard, unless, apart, instead, minus, subtract, outside and their forms; a word ending in n't; a word written with un- or non- in front ("unmarked", "non-hold") |
| Condition | least, most, more, fewer, less, greater, higher, lower, above, below, under, between, before, after, since, until, prior, only, if, when, whether, per, each, every, average, mean, median, share, percent, proportion, ratio, rate, fraction, half, double, twice, times, exceed, within, maximum, minimum, the superlatives, first, last, second to tenth, next, previous, consecutive, same, both, either, exactly, equal, than, versus, compared, difference, gap, lead, round, nearest, distinct, different, unique, separate, once, again, repeat, duplicate, many, much, inclusive, exclusive, included, including, weekday, working, business, holiday, recent, newest, oldest, positive, negative, credit, refund, gross, absolute |
| Structure | What the scan reports where a number or a day stands with a comparison it cannot place ("1 without what it measures", "two comparisons on one number", "a day without a comparison") |
| Restriction | An unread word directly before a noun of the release, which restricts that noun ("credit operations", "pending checks", "urgent stations"); "which" before the noun it asks about is no restriction |

A word the scan reads is never ignored: "not marked as X", "does not carry the X marker" and "lacking the X marker" are read as X false, "never had a Y" as no Y, "other than Z" as every place but Z, and those plans are listed. The class lists are closed and coarse on purpose: a word of them that is harmless where it stands ("both days included" written where no clarification reads it, "keeping credits as negative amounts") also refuses the reading. Where in doubt, nothing is listed.

Two checks are made on each plan before it is listed (`safe`):

- The parent's own day. On a release with a parent record, a question that names the parent's day field or a word built on its first word ("requested", "requests" beside `request_day`; a word of that stem directly before an amount, "signed amounts", names a field) never gets a plan that bounds the row day of the detail rows or picks its weekday. A plan that bounds the parent's day is built only from conditions linked to that word (see Reading Added For Reach), so the reverse cannot happen.
- An impossible plan: an empty day window, an empty range of a field, no weekday or no state left, two bounds on one kept quantity that no value meets, or a kept count of exactly 0 beside a bound that 0 fails, or beside an answer, over rows that count is taken over (those rows are then none). Such a plan is never listed.

The numbers of a clause are hard evidence wherever the clause stands. The one exception is a day of the month written beside its month name inside an aside ("1 January to 31 December"): it must be a day of a bound of the plan, so a restatement narrower than the window ("in March 2026, from 1 March to 15 March") lists nothing. Two kinds of clause are read here as statements about the plan, and left out of the scan:

- A restatement of days: only days of the month, ISO days, years and the words of a range and of their inclusion ("from 1 March to 31 March inclusive", "1 January to 31 December, both included"). Its days must be days of a bound of the plan; "inclusive" or "included" closes the window on both ends, so a plan with an open end is not listed. A clause of range words alone directly behind a restatement in its sentence ("both included") is part of it.
- A number said to count or not, and nothing else ("9 does not", "exactly 499 is not counted"). The plan must have a bound beside that number (within 1 of it), and the statement must hold of every such bound: beside "at least 10", "9 does not" agrees and "11 does not" lists nothing.

Clarifications the strict reader reads stay binding, with one exception: a clarification of repeated rows or of signed amounts (`PREFERRED`) only chooses among plans. Where no plan agrees with one, every plan stays, because on Sets A to G those two kinds contradicted every plan only where the clause was read wrongly.

### Reading Added For Reach

Each item below is read by structure in the strict scan or is a shape of the plan family, never a phrase keyed to one question; the strict reader reads with it too, and still offers a plan only when every word is read.

| What | Read As |
|---|---|
| The parent's own day | A day, a window or a weekday condition directly behind the parent's day word ("requested on a Saturday or a Sunday between 1 January and 31 March", "with a request day in March 2025"), over a closed list of small words, is a condition on the parent's day (`pdays`, `pweekdays`), always of the scope. It is lowered as a test on `opened`. |
| A difference of two named places | "How many cents more is A than B": the comparative directly behind the asked unit, with its "than", is the difference. "Which dye house has the higher total, Amber or Madder": the choice of two after "which" and a comparative becomes the two sides. The candidate reader lists the difference with and without its sign; "as a positive whole number" (never below zero) keeps the unsigned one and "give a negative number" the signed one. "The two totals" uses 2. A clarification that a place without rows counts 0 agrees with a difference of two places. |
| The lead of the top group over the second | "Second" before a superlative or "place" ("the network with the second most", "the dye house in second place"), beside one largest and a place noun: the largest count of a place minus the second largest, 0 when two share the largest, every permitted place taking part. Counts of rows or entities only. |
| Ordinals of stages | "Second," and "Third," that open a stage are read with the comma behind them, so their clause is no unread clause. Ranks beyond the second are not read. |
| A bound tied to a total | "Then count how many stations have a total above 500 readings": the total defined before is the one the bound points back to; a count of entities is never that total. |
| A year that scopes a total | "Its 2025 treatments", "whose 2025 total": a year before the rows or a total, the same as the window of the question, is that window named again; another year is a window of its own. |
| A spread across regions | Read before this draft; on Set H it failed on the words of its clarification, not on the shape. |
| "For each of those batches" | A grouping cue over "those" and "these". |

### Rendering

`render` builds the sentence from the plan alone, never from the question. It names what is counted or added ("the number (each row counted) of", "the signed sum (negative values lower it) of", "the number of distinct ... values among"), the rows with each condition in the release's own names, each bound with its edge in words ("at least", "more than", "on or before", "before"), the parent's own day ("the work order request_day is on or after 2025-03-01"), each stage in order, what a group without matching rows contributes, the rule that breaks a tie, a difference without its sign ("the larger minus the smaller, so never below 0") and the lead ("the largest minus the second largest, 0 when two ... share the largest"). The scope of a plan is merged into the rows of every quantity, as the plan language applies it. `tests/test_span_evidence_choice_reader.py` renders 76 different plans across every shape of the family on two releases and checks that no two sentences are equal; `tests/test_span_evidence_choice_reach.py` does the same for the new shapes; every candidate list of Sets A to I is checked the same way.

### Offer

One to eight candidates are one bounded choice and the skip, each option carrying its sentence. They are listed in the order of the identity of each plan (a hash of the question, the release and the typed plan), which is the order the request lists them; no score decides it. More than eight candidates offer the skip alone. A chosen candidate is decided as every staged choice is and admitted on its own verified statement; `program` marks it `source=candidates`, `exact=no`.

### Tests

| File | Holds |
|---|---|
| `tests/test_span_evidence_choice.py` | Sets A to H measured and recorded per calculation and per set; no list of Sets A to H holds only wrong plans; no absent-fact question is offered a calculation |
| `tests/test_span_evidence_choice_safety.py` | The trap set: 42 questions on the textile, maintenance and weather fixtures, three authors who saw only the plain facts of one fixture, three further authors for the reference queries; every list is empty or holds an exact plan, no wrong plan stands alone, the wrong plans beside a right one are counted (0) |
| `tests/test_span_evidence_guard.py` | The rules of the guard, each on the question that broke the list as first built: negations read or refused, the classes of words, aside numbers, restated windows, the parent's day, impossible plans, restricting words |
| `tests/test_span_evidence_choice_reach.py` | Each added link and shape on its question, exact against a plain query on every population, and the lead on rows with ties and empty places |
| `tests/test_span_evidence_choice_reader.py` | The renderings, the hard evidence, the offer and its order, the cap, the path |
| `tests/test_span_evidence_claims.py` | The claims reader: each frame in several wordings, sentences it must not read, and lists kept exact or emptied by a clarification, every figure from rows |
| `tests/test_span_evidence_choice_claim_traps.py` | The claims trap set: 42 questions whose clarification changes the figure, with the same assertions as the first trap set |
| `tests/test_span_evidence_choice_set_i.py`, `tests/test_span_evidence_choice_set_j.py` | Sets I and J, recorded per calculation and per set |

### Measured Lists

An oracle hit is a calculation with an exact candidate on populations that give more than one figure; a trap is a calculation with candidates and no exact one. Sets A to H are development sets for this draft: the guard was written after QA's measure and Set H; the reach of Part 2 was written beside Set H.

| Set | Reader | Calculations | Strict Exact | Oracle Hit | With Candidates | Mean, Maximum Candidates | Traps | No Candidate |
|---|---|---|---|---|---|---|---|---|
| A to G (pooled) | Before the guard | 96 | 53 | 69 | 71 | 1.06, 5 | 2 | 25 |
| A to G (pooled) | With the guard | 96 | 53 | 58 | 58 | 1.07, 5 | 0 | 38 |
| A to G (pooled) | With the guard and the added reading | 96 | 53 | 58 | 58 | 1.07, 5 | 0 | 38 |
| H | Before the guard (its single run) | 24 | 6 | 10 | 12 | 1.08, 2 | 2 | 12 |
| H | With the guard | 24 | 6 | 8 | 8 | 1.00, 1 | 0 | 16 |
| H | With the guard and the added reading | 24 | 8 | 14 | 14 | 1.00, 1 | 0 | 10 |

The two absent-fact questions of Sets A to G that were offered a calculation (D81-5, "the fifth floor or higher"; F52b-5, "approved annual maintenance budget") are offered none: "fifth" and "if" are words of meaning the reading ignored. None of the 30 absent-fact questions of Sets A to H is offered a calculation.

The guard costs reach where a harmless clarification is read by no clarification reader. Of the calculations of Sets A to H listed with an exact plan before the guard, these list nothing now, each on the word named: B81-2 ("the answer is 0 if two or more wings share ...": a comparison on 2 it cannot place), B82-1 ("a movement with a missing pallet count is not counted": missing), D91-2 ("adds every fee once per test id": every), E91-1 ("a refund is not more than 5,000": a comparison on 5000 it cannot place), E91-2 ("treat refunded tests like any other test": refunded), F51b-1 ("a credit never reaches the 5,000-cent threshold": the dye cost of an unread clause), F51b-2 ("letting credits reduce the total": credits), F52b-2 and G51c-2 ("the gap is the same whichever is taken": same), G94a-2 ("if several branches tie": if), G94a-3 ("both included" not joined to its restatement: both), H51b-4 ("a batch with no treatments in 2025 is not kept": not), H53b-3 ("plain calendar days with no time zone shift": no). Each of these words, in another question, is one a careless reading drops with a wrong figure. The four traps of Sets A to H before the guard (F51a-2, G94a-4, H52a-3, H52a-4) list nothing or, for H52a-3, the exact plan of the parent's day.

The trap set, before and after:

| Reader | Questions | Lists | Lists With Only Wrong Plans | Wrong Beside Right |
|---|---|---|---|---|
| Before the guard (draft 25, committed) | 42 | 24 | 7 | 2 |
| With the guard and the added reading | 42 | 13 | 0 | 0 |

Set I is 30 new questions (`tests/test_span_evidence_choice_set_i.py`): six new authors, two on each of the textile, maintenance and weather fixtures, given the released facts in plain words and the brief of the breadth test only, and a further author for the 24 reference queries. The authors wrote before the reader of this draft was frozen; nobody read their questions until it was. The reader files were hashed at the freeze, Set I was run once, and nothing was changed afterwards.

| Set | Calculations | Strict Exact | Correct Plan Listed | Traps | With Candidates | List Lengths | No Candidate |
|---|---|---|---|---|---|---|---|
| I (single run) | 24 | 0 | 2 | 0 | 2 | 2 and 1 | 22 (21 no plan, 1 a false absent fact) |

None of the six absent-fact questions is offered a calculation; for all six the strict reader names a phrase of the missing fact ("volume of water", "litres of water", "spare parts", "priority customer" with "handled by a technician" and "years of experience", "repair cost" twice).

Why the 22 calculations without an exact candidate have none, read by hand after the run:

| Reason | Calculations |
|---|---|
| The guard refused a harmless clarification no reader reads | I51a-1 ("ignore the sign and size of the dye cost": ignore), I51a-2 ("using every treatment row once": every), I51a-3 ("repeated rows on the same day change nothing": repeated), I51a-4 ("exactly 0 or below does not count": two comparisons on 0), I51b-1 ("a row at exactly 0 cents does not": not), I51b-4 ("rows with 0 metres add nothing": nothing), I52a-1 ("a credit never reaches the bound": credit), I52b-1 ("credits are below the bound": below), I53a-1 ("even if ... two rows look alike": if), I53a-3 ("counting both January 1 and December 31": both), I53a-4 ("since every station above the bound counts": since), I53b-3 ("so that both end dates count": both), I53b-4 ("treating credits as the negative amounts they are": credits) |
| "Compare" opens the question | I52a-2, I52b-2, I53a-2, I53b-2 ("Compare the three workshops ...", "Compare the Dune network with the Marsh network ..."): a word of the condition class; the shapes behind them are a spread (I52a-2, I52b-2), a difference of two that is 0 when the second is larger (I53a-2, not in the family) and a difference without its sign (I53b-2) |
| Words of a span read as conditions | I52b-3 ("the later date minus the earlier date": later) |
| A false absent fact | I51b-3 ("without adding one for the start day": "start" named as a missing fact) |
| Evidence not linked | I52b-4 ("for each work order, first add up ...": "first" inside the sentence read as a first day), I53b-1 ("the total number of readings ... a reading count of 40 or more": the bound read as a bound on a total without the entity) |
| Plan shape missing | I52a-3 (the largest signed day gap from the request day to every operation of a work order) |

On wording the reader was not written beside, the list is short and safe and its reach is low: 2 of 24, against 10 of 24 on the single run of Set H before the guard. The guard alone accounts for 13 of the 22 misses; each is a clarification that a reader of clarifications could read without the list growing less safe.


### Limits Of The Candidate Reader

- The guard is a closed list of word classes. A word outside them that changes the figure and stands where the restriction rule does not look (after its noun, as a predicate: "checks that were late") is still ignored. The trap set gives no wrong list; it does not prove there is none.
- The guard refuses harmless clarifications it cannot read; the reach of the list is bounded by the clarification readers of the strict path.
- A plan with a condition on the parent's day is listed only where no condition stands on the row day: a question with both ("operations in March of work orders requested in 2024") lists nothing.
- "Whatever its operation day" agrees with a plan that bounds the parent's day; a scope clause that names days without naming the day field ("over all days") agrees with it too.
- The lead is read for counts only; a lead of a sum and any rank beyond the second are not in the family.
- A list can still hold a wrong plan beside a right one (F52b-1: four placements of its conditions beside the exact one). The small model chose the right one in QA's measure; that is a measure of the picker, not a guarantee.
- The preference of repeat and sign clarifications rests on what Sets A to G showed; a correct clarification of those kinds that every plan contradicts no longer removes the plans.

## Claims Reader (`span_evidence_claims`; For Measurement Only)

The candidate reader never ignores a clarification sentence. A clarification is taken, because the claims reader read every word of it into typed claims about the plan, or it stays what it was: a clause whose words of meaning keep the list empty (see Safety Of The List). Taking a clause is decided by reading, never by a list of whole sentences: the reader cuts a sentence into segments and propositions and reads each proposition with one frame, which accounts for every word as a word of the frame, a release term it reads, or a plain word.

```mermaid
flowchart TD
    Q[Question] --> S[Sentences]
    S --> G[Segments: cut at commas, colons, dashes, brackets; a list of values whole; a bracketed apposition inside its host; a conditional joined to its consequent]
    G --> A{Asks, or the first segment of an asking sentence?}
    A -- yes --> M[Main content: never taken]
    A -- no --> C{Opens with compare?}
    C -- yes --> O[The opener is a compare claim; the rest of the clause stays main content]
    C -- no --> P[Propositions: cut at but, so, since, because, which, even if; and or or cut only where both sides read; a proposition without its subject takes the one before]
    P --> F{Every proposition read by one frame, every word accounted for?}
    F -- no --> U[Not taken: its words stay under the guard]
    F -- yes --> K{A concession without a statement of how rows count in its sentence?}
    K -- yes --> U
    K -- no --> T[Taken: its claims bind every plan]
```

A clause of main content is claimed when every one of its tokens was taken. A claimed clause is left out of both readings, out of the words a reading ignores, and out of the numbers and days the hard evidence requires (its claims check them); a release value it names must still be a value of the plan. Each claim must be true of a plan (`holds`), or the plan is dropped. A claim the family can never make true drops every plan, so the list stays empty.

| Frame | Reads | Claim | True Of A Plan When |
|---|---|---|---|
| Sign | "letting credits (negative amounts) reduce the total", "the total is lowered by credits", "treating credits as the negative amounts they are", "with credits netting against charges" | `sign` effect or in | No bound on each row shuts amounts below zero out; for effect, the plan sums an amount |
| Sign | "credits are left out", "credits are not included", "a credit never reaches the bound and is left out", "credits are below the bound so they never count" | `sign_out` | A bound on each row lets no amount below zero through |
| Sign | "credits are negative charges" | `aside` | Always: it says only what a credit is |
| Repeat | "count each treatment row once", "every row is a separate check", "count repeated rows each time they appear", "including repeats on the same day", "count check rows, not stations", "a station with two such checks counts twice" | `rows` | The plan counts or adds rows, directly or in a stage, or is a span |
| Repeat | "each batch counts once", "count batches, not rows", "a batch with three treatments counts once" | `once` | The plan counts entities |
| Repeat | "repeated rows on the same day change nothing", "duplicate rows make no difference" | `neutral` | The plan is a span, a count of entities or of days, with no bound on a count or a sum |
| Repeat | "even if the same batch appears in several rows", "even if it looks like a repeat of another row" | none | Taken only beside a `rows` or `once` claim of its sentence |
| Edge | "a charge of exactly 25,000 cents counts", "exactly 1,000 does not count", "a row at exactly 0 cents does not", "a batch whose total is exactly 0 or below does not count" | `edge` number, counts, row or total, field, below or above | Every bound beside the number (within 1), of the row or the total and the field named, gives that verdict on the number and, for "or below" and "or above", on the two values past it; the plan has one |
| Days | "counting both January 1 and December 31 as part of the year"; "both end dates count"; "if they fall on a weekend" | `days_in`, `ends`, `weekend` | Each named day of the month is a day of an inclusive bound; every day bound is inclusive; the weekdays of the plan are Saturday and Sunday |
| Span | "with the earliest day counting as day 0", "without adding one for the start day", "the later date minus the earlier date", "the two ends are not both added in", "two treatments on the same day give 0", "a same-day operation counts as 0 days" | `span` | The plan measures days as a difference (a span, a wait, a pause); "add one" is never read |
| Unit | "give the answer as a whole number of cents", "answer with one integer", "use whole minutes", "no rounding" | `unit` | The plan reports that unit |
| Scope | "ignore the sign and size of the dye cost"; "use the check_day date as given", "with no time zone shift"; "across all of its checks" | `field_open`, `aside` | The plan neither bounds nor sums that field; always |
| Ties | "if two houses tie, just use their shared value", "the gap is still the highest total minus the lowest", "stations tie freely here, since every station above the bound counts", "if the two networks tie, answer 0", "the smaller batch id wins", "the one that comes first alphabetically" | `ties` use, free, zero, break; `spread`; `kept_up` | As for the `ties` clarification; the plan is a spread; the plan keeps entities by a lower bound |
| Ties | "if two days tie, take the later day" | `ties` day | Never: a tie broken by a day is not in the family |
| Empty | "if no treatment qualifies, answer 0", "answer 0 if nothing qualifies", "and 0 if none has a negative total" | `empty` 0 (with the restated bound) | The plan gives 0 on nothing, as the `void` form; the restated bound is the plan's |
| Empty | "if nothing qualifies, answer -1" | `empty_other` | Never |
| Empty | "a dye house with no rows has a total of 0 and still takes part", "work orders with no operations have a total of 0 and so do not qualify", "rows with 0 metres add nothing but still belong to their batch" | `fill`, `zero_fails`, `zero_in` | The plan fills that group with 0; 0 fails every bound on the total; the plan sums that field and no bound on each row shuts 0 out |
| Compare | "Compare the three workshops", "Compare the Dune network with the Marsh network on ..." | `compare` | A difference of exactly those two, or a spread, lead, top or peak over every place of that kind with a place without rows taking part |
| Clamp | "if Marsh has more, or the two are equal, answer 0" | `clamp` | Never: a difference held at 0 is not in the family |
| Measure | "meaning the signed sum of dye_cost_cents" | `measure` | The plan sums that field, signed |

What no frame reads is not taken: a word outside the frame ("only", "except", "instead", "partly", "unless", "twice" outside an owner, "nearest"), a release value inside a claim that does not check it ("each Bleached batch counts once"), a second number, a negation that turns nothing the frame reads. Words of the strict reader's clarifications are read a second time here: a `rows` or `sign` claim binds, while the same sentence read only as a strict note of repeated rows or signed amounts still only chooses among plans (`PREFERRED`). Making those notes binding as well was measured and not kept: it lost 7 exact lists of Set I, one of Set H (H51b-1) and one of the first trap set (X52-3), each where the strict note was read wrongly.

Two single links are read by general rules in the shared scan and in the claims reader, never keyed to a question: a stage word directly before a verb of computing opens a stage at a clause opening inside a sentence ("For each work order, first add up ..."), not only at its start; and the words of the absent facts the strict reader names are no fact when every one of them stands only in clauses the claims reader took ("without adding one for the start day"). "Later" inside a span is read by the span frame. The strict path still offers a plan only when it reads every word; it gains the stage word through the shared scan, which turns I52b-4 into a strict exact plan.

### Measured Lists With Claims

| Set | Reader | Calculations | Strict Exact | Correct Plan Listed | Traps | With Candidates | No Candidate |
|---|---|---|---|---|---|---|---|
| A to G (pooled) | With the guard (draft 26) | 96 | 53 | 58 | 0 | 58 | 38 |
| A to G (pooled) | With claims | 96 | 53 | 59 | 0 | 59 | 37 |
| H | With the guard (draft 26) | 24 | 8 | 14 | 0 | 14 | 10 |
| H | With claims | 24 | 8 | 14 | 0 | 14 | 10 |
| I | With the guard (its single run) | 24 | 0 | 2 | 0 | 2 | 22 |
| I | With claims (a development set) | 24 | 1 | 18 | 0 | 18 | 6 |

The longest list is 5 on A to G and 2 on Sets H and I. On Set A to G, F52a-4 gains its exact plan. None of the 36 absent-fact questions of Sets A to I is offered a calculation. The six calculations of Set I without a candidate: I52a-3 (the plan shape is missing), I53a-2 (a difference held at 0: `clamp`, correctly empty), I53b-1 (a bound on a reading count of rows read as a bound on a total), I53b-2 ("the network with the larger count ... than the other one" is not read as the unsigned difference of the compared pair), I53b-3 (its only window stands in the restatement), I53b-4 (the network condition beside the stage is not linked).

The trap sets:

| Set | Questions | Lists | Lists With Only Wrong Plans | Wrong Beside Right |
|---|---|---|---|---|
| First trap set (`test_span_evidence_choice_safety.py`), draft 26 | 42 | 13 | 0 | 0 |
| First trap set, with claims | 42 | 14 | 0 | 0 |
| Claims trap set (`test_span_evidence_choice_claim_traps.py`), with claims | 42 | 2 | 0 | 0 |

The claims trap set is 42 questions by three new authors, one per fixture, each holding one sentence that looks like a harmless clarification and changes the figure (credits left out, each entity counted once or each row counted, a value on a limit that does not count beside "at least" or counts beside "more than", a scope with an exception, a tie broken the other way, an empty set that gives -1 or 1, a worked example against the bound, an apposition that redefines the measure, a restated window that differs); three further authors wrote the reference queries with every sentence binding. Of its 42 questions, 2 are listed, both with the exact plan alone (Y51-5, Y51-10). While it was built, one question listed only wrong plans: Y53-3 ("Count check rows, not stations: a station with two such checks counts twice"), where the strict note of repeated rows contradicted every plan and so, as a preference, kept the distinct counts. The claims reader reads both clauses into binding `rows` claims and the list is empty; the question stands in the set as its regression.

### Set J (Single Run)

Set J is 30 new questions (`tests/test_span_evidence_choice_set_j.py`): six new authors, two on each of the textile, maintenance and weather fixtures, given the released facts in plain words and the brief of the breadth test only, and a further author for the 24 reference queries. The authors wrote while the claims reader was being built; nobody read their questions until it was frozen. The reader files were hashed at the freeze (`span_evidence_claims.py` 7f0ddb00..., `span_evidence_choice.py` e8274b30..., `span_evidence_items.py` b8176716..., `span_evidence_guard.py` 1166fb46...), Set J was run once, and nothing was changed afterwards.

| Set | Calculations | Strict Exact | Correct Plan Listed | Traps | With Candidates | List Lengths | No Candidate |
|---|---|---|---|---|---|---|---|
| J (single run) | 24 | 3 | 5 | 0 | 5 | 1 each | 19 (16 empty, 3 a false absent fact) |

The five listed calculations are J51a-3, J51a-4, J51b-4, J52a-4 and J53a-3, each with the exact plan alone; J51a-4, J52a-4 and J53a-3 are strict plans. None of the six absent-fact questions is offered a calculation; the strict reader names a phrase of the missing fact for all six ("water consumption", "staff", "technician" with "years of experience", "paid to external suppliers for spare parts", "technicians", "battery voltage").

Why the 19 calculations have no candidate, read by hand after the run:

| Reason | Calculations |
|---|---|
| A greeting or a preamble sentence no frame reads ("Hi team", "I need a quick date check on our workload", "for our reliability review I need a count of instrument checks"): its words stay under the guard, or are named as absent facts | J51b-1 ("at larger volumes": larger), J51b-3 (false absent facts: hi, need, quick, check, workload), J53b-1 (false absent facts, beside "a check on exactly 1 March 2024 is included": an edge on a day, which no frame reads) |
| "Compare" inside a preamble, not at a clause opening ("I'd like to compare the four dye houses on dye spend", "I want to compare the five networks on faults") | J51b-2, J53b-2 (also "ties do not matter because only the two counts are subtracted") |
| A sign clause in words the sign frame lacks | J51a-1 ("they never pass the cost test": test is no bound word), J52a-1 ("never above the limit so they drop out on their own": "above" negated is not read as beneath), J51a-2 ("ignore credits and zero-cost rows": zero-cost) |
| A statement of repeated rows in words the repeat frame lacks | J53a-4 ("adding every row": no mark of repetition), J53b-4 ("every check row is included in the sums": no mark, so its concession is not taken), J53b-3 ("including rows that look like duplicates"), J52b-1 ("operations that look like duplicates (same work order, day and charge) each count separately"), J52b-4 ("duplicate-looking operations each counted"), J52b-2 ("operations that look like duplicates each count", beside "I want the gap" cut from its comparison by a comma) |
| A restatement of a bound with "only" | J53a-1 ("so only 41 and above") |
| A worked example in words the span frame lacks, beside a day field named against another | J52b-3 ("two work orders requested on the same day give 0", "not the operation days") |
| An asking clause without its noun, and "ignore" of a state | J52a-3 ("how many were done on a Saturday or a Sunday", "ignore the outcome") |
| A comparison word between the compared pair and its quantity | J53a-2 ("by the number of check rows each has": each) |
| A false absent fact | J52a-2 ("the work order the operation belongs to": belongs) |

On wording the reader was not written beside, the claims reader moves the list from 2 of 24 (Set I, single run) to 5 of 24 (Set J, single run), with no trap in either. On its development set (Set I) it reaches 18 of 24. The gap between the two is the open wording of clarifications: each Set J miss is a clarification or a preamble whose words no frame reads, and the guard keeps each of those lists empty.

### Re-Recorded Counts

`test_span_evidence_choice.py`: F52a-4 from empty to one exact candidate; Set F from 10 to 11 hits (14 to 15 candidates, 14 to 13 without one); Sets A to G pooled from 58 to 59 hits (62 to 63 candidates, 38 to 37 without one). `test_span_evidence_choice_safety.py`: X51-6 from empty to one exact candidate. `test_span_evidence_choice_set_i.py`: 15 calculations from empty or missing to one exact candidate, I52b-4 from empty to a strict exact plan; the row from 0 strict exact, 2 hits, 3 candidates and 22 without one to 1, 18, 19 and 6.

### Limits Of The Claims Reader

- Its frames are closed: open wording, a greeting, a preamble or a clause cut by a comma from its subject stays unread, and the guard keeps the list empty. Set J shows 19 such misses.
- A claim is checked against the view of a plan, not against the rows: a frame that reads a sentence wrongly but agreeably keeps a plan the author did not mean. The two trap sets and Sets A to J give no wrong list; they do not prove there is none.
- A strict note of repeated rows or signed amounts still only chooses among plans; where the claims reader does not read the same sentence, a contradicting note keeps every plan, as Y53-3 did before the contrast and the owner were read.
- "Compare" is read only where it opens a clause; the unsigned difference written as "the network with the larger count ... than the other one" is not read.

## Flagged Lists (`span_evidence_flagged_path`; For Measurement Only)

The guard keeps a list empty when a reading ignores one word of meaning. The flagged path measures the other division of work: the list is built anyway, and the request names each word it was built without, so the model decides, on a narrow question, whether those words change the calculation. Nothing calls this module; `span_evidence_choice_path` and `span_evidence_path` are unchanged by it.

```mermaid
flowchart TD
    Q[Question] --> C{Candidate reader}
    C -- strict or candidates or over --> SAME[The request of span_evidence_choice_path]
    C -- missing --> MISS[The missing branch and the skip]
    C -- empty --> R[Read again: the guard records each unread word of polarity, condition or restriction and lets the reading through]
    R --> S{A report of the scan, or a word that cannot be quoted?}
    S -- yes --> NO[That reading lists nothing]
    S -- no --> P[Every plan of the family that uses the hard evidence; no plan a read claim contradicts; no impossible plan; no row day beside the parent's day]
    P --> K{How many plans}
    K -- none --> SAME
    K -- one to eight --> F[Flagged list: the section of unread words, the options, the skip]
    K -- more than eight --> SK[The skip alone]
    F -- request over the byte limit --> SK
```

The section stands between the catalog and the options; the request is otherwise the staged choice of the span path, with the same system text and the same choice-or-skip schema, one call per question:

```text
Words not read
The options were built without reading these words of the question:
- "never" in: "Credits are negative amounts, so they never pass the cost test."
Choose an option only if its text states the whole calculation, including what these words require. Otherwise reply {"skip":true}.
```

Each word is quoted with the sentence it stands in, as written in the question; words of one sentence share a line. The words listed are those of every reading that is built, so a word of a reading that gave no plan can be listed too. A request is held to the shared seal of 8,400 bytes; above it the skip alone is offered. A chosen flagged option is decided as every staged choice is; `program` marks it `source=flagged`, `exact=no`, `unread=<the words>`. `audit` gives under `flagged` whether a flagged list is offered, its stage and reason, the words with their kind and sentence, and the number of plans.

### Rendering For Comparison

A flagged option is compared by the model with a clarification sentence, so every rendering states its filters, its sign rule, how rows or entities are counted, its edges, how days between two days are counted and its value when nothing qualifies. Added for that: a span or a wait says "(a difference of days, 0 when both are one day)"; a difference of two says "a side without such rows counts 0"; a count of kept entities, a count of entities with a row, a sum or count over kept entities, a budget over kept records, a spread over entities and a count of places that meet a bound say "or 0 when ..." where they did not. No recorded expectation changed; `tests/test_span_evidence_flagged.py` checks that every listed plan of every set states its empty value and gives 0 on the empty population, that a span of one day is 0 and of three days apart is 3, and that a difference with an empty side counts that side 0.

### Offline Measure

`tests/test_span_evidence_flagged.py` records, per question of Sets A to J, X and Y: whether a flagged list is built and offered, the unread words, the plans, and how many agree with the reference on every population. No model is called: this is the ceiling a perfect picker reaches and the exposure a careless one meets.

| Set | Questions | Flagged | Offered | Oracle Hit | Wrong As A Whole | Exact Beside Wrong | Plans | Longest | Over Cap | Over Bytes | Absent Facts Flagged |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 15 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| B | 15 | 1 | 1 | 1 | 0 | 0 | 1 | 1 | 0 | 0 | 0 |
| C | 15 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| D | 15 | 2 | 2 | 1 | 0 | 0 | 2 | 1 | 0 | 0 | 1 |
| E | 15 | 2 | 2 | 2 | 0 | 0 | 2 | 1 | 0 | 0 | 0 |
| F | 30 | 3 | 3 | 2 | 0 | 0 | 3 | 1 | 0 | 0 | 1 |
| G | 15 | 2 | 2 | 2 | 0 | 0 | 2 | 1 | 0 | 0 | 0 |
| H | 30 | 6 | 6 | 5 | 1 | 1 | 8 | 2 | 0 | 0 | 0 |
| I | 30 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| J | 30 | 8 | 7 | 8 | 0 | 1 | 9 | 2 | 0 | 0 | 0 |
| A to J (pooled) | 210 | 24 | 23 | 21 | 1 | 2 | 27 | 2 | 0 | 0 | 2 |
| X | 42 | 10 | 10 | 6 | 4 | 1 | 11 | 2 | 0 | 0 | 0 |
| Y | 42 | 8 | 8 | 2 | 6 | 0 | 8 | 1 | 0 | 0 | 0 |

J51b-2 is flagged and not offered: the span path keeps its own outcome. The two absent-fact questions flagged are D81-5 ("the fifth floor or higher": fifth, higher) and F52b-5 ("approved annual maintenance budget": exceed, if, within, negative, not); for both the strict reader names no fact, and the flagged list offers a calculation the model must skip. On the adversarial sets the lists wrong as a whole are X51-10 (an average), X52-7 and X53-2 ("never"), X53-5 ("excluding"), Y51-1, Y51-8, Y52-3, Y52-10, Y52-13 and Y53-13; X52-5 holds the exact plan beside a wrong one. Y52-13 names only "each": the word that changes its figure ("all regions but Heath") is in no class of the guard, so the section does not name it.

### Limits Of The Flagged Path

- The section names only words of the guard's classes. A word outside them that changes the figure is neither read nor named (Y52-13).
- A flagged list can hold a calculation for a question whose fact the data lacks (D81-5, F52b-5); only the model's skip keeps it from being answered.
- The words of every built reading are named, also of a reading that gave no plan; a long list of harmless words can hide the one that matters.
- The offline table is a ceiling and an exposure, not a measure of the model: whether a small model skips the wrong lists is measured live, apart.

## Word-Level Operators (`span_evidence_operators`; For Measurement Only)

Behind the guard the candidate reader lists no wrong-only list, and it lists nothing for most unseen questions: the guard refuses a list on one unread word of a few closed classes. An operator reads such a word with its operands and gives the plan a transformation or a statement, so the word produces plans instead of a refusal. The strict reader, the guard, the claims reader, the notes reader and the flagged path are unchanged; `span_evidence_choice_path` reads through `span_evidence_operator_choice.read`, which returns the candidate reader's outcome wherever that reader lists plans or names a missing fact.

```mermaid
flowchart TD
    Q[Question] --> B[Candidate reader span_evidence_choice]
    B -->|strict, missing, over| K[Outcome kept as it is]
    B -->|candidates| A{An unread all before a condition}
    A -->|no| K
    A -->|yes| F
    B -->|empty| F[find: operators on unread words]
    F -->|no operator| K
    F --> R[Take operator words out of the scan, read the rest again]
    R --> G{A word of meaning still unread}
    G -->|yes| E[No list, the word is named]
    G -->|no| P[Plans of the family for the rest]
    P --> T[One reading of every operator applied to each plan]
    T --> C[Hard evidence, claims, clarifications, admission, stated days]
    C --> L{Plans left}
    L -->|none| E
    L -->|more than the cap| S[Skip alone]
    L -->|one to eight| R2{One reading of every operator}
    R2 -->|no| S
    R2 -->|yes| O[List in the stable order, sealed request]
```

### Modules

| Module | Role |
|---|---|
| `span_evidence_operators` | `find(clauses, unread, release)` returns the `Use`s of a question: operator name, words consumed, tokens taken out of the scan, and the `Reading`s (a text and a function from a plan to a plan or to nothing). No model, no data, no release name. |
| `span_evidence_operator_choice` | `read(question, release)` returns `Operated(choice, operators, words, readings, why)`: the list, the operators read, the words they consumed, the reading each listed plan took of each operator, and why nothing is listed. `summary` is the audit form. |
| `span_evidence_choice_path` | Reads through `span_evidence_operator_choice`; the audit of a list adds `operators`, `consumed`, `readings` and `why`. Request seal, cap, order, decision and roles are those of the candidate path. |

### Operators, Word Classes And Readings

| Operator | Words | Readings (One Plan Per Reading) |
|---|---|---|
| negation | not, n't, non, never, no, without, neither ... nor | The rows that match are left out. With never, no and without: the entities with such a row are left out (never has only this reading; no and without take the row reading only where rows are counted, not entities). |
| exclusion | unless, except, excluding, exclude, ignoring, ignore, omitting, skip, disregard, besides, leaving out, apart from, aside from, other than, not counting, not including | The rows that match the rest of the clause are left out; where the clause names the entity, the entities with such a row are left out (plain, among the other conditions, and on a release with parent records also with the records without rows). |
| condition | if, when, provided (also after only) | Only the rows that match the condition directly behind the word. A bound is no operand. |
| universal | every, each, all before the row noun and a condition; only before a condition; a floating all | The entities with no row that fails the condition and at least one row that meets it; on a release with parent records also the reading that keeps a record without rows. |
| occurrence | once, twice, N times, again, repeatedly, after more than, at least, exactly, only | The entities with exactly, at least or more than that many matching rows. A bare number lists both exactly and at least. |
| difference | subtract A from B; A less B; A net of B | The second quantity is taken from the first, with its sign. |
| sign | ignoring credits; credits never pass the limit; they drop out on their own | Rows below zero are left out, or a statement that a bound on each row lets no amount below zero through. |
| quantifier | each, every, all, per before a noun; each alone | Statement: rows are counted or added one by one, or the plan forms one group per entity or per place. |
| distinct | distinct, different, unique, separate | Statement: entities or days are counted once. |
| comparison | compare A with B | Statement: the plan compares those places. |
| threshold | a clause that restates a bound | Statement: the plan holds that bound. |
| boundary | included, inclusive, both ends, itself counts; excluded, exclusive | Statement: the day bounds count their ends, or do not. |
| edge | exactly N counts, or does not | Statement: every bound beside N agrees. |
| empty | if none qualifies the answer is 0 | Statement, true of every plan of the family. |
| absent | an entity with no row is left out | Statement: no group without rows is counted. |
| concession | even if the same one appears twice | Statement about repeated rows that changes no plan. |
| likeness | (same record, day and amount), only beside a remark that rows are counted one by one | Statement: rows are counted one by one. |
| ties | ties do not matter because only the two totals are compared | Statement: the plan picks no single group. |
| open | whatever the status; ignore the place | Statement: the plan puts no condition on that field. |
| other | with no row of any other status | Statement: the plan keeps the entities with no row outside the condition. |

A transformation changes the plan; a statement returns the plan unchanged where it is true of it and drops the plan where it is not. Transformations run first, in reading order, then statements, so a statement is checked on the plan that is listed. The rendered text of a transformed plan states the reading in the words of the family ("is exactly 2", "is at least 2", "where diagnosis_code is not Passed is exactly 0"), and the audit holds the reading text per plan.

### Guard Rule

- An operator is tried only on a word the scan leaves unread, and only when it reads its operands in full: a word of meaning between the operator word and its operand is no match.
- The words an operator consumed are taken out of the scan and the rest of the question is read again by the candidate reader's own clause reader and guard. A word of meaning that no hard evidence, no claim and no operator consumed refuses the list, as before. The guard itself is not changed.
- Every listed plan passed one reading of every operator of the question: the consumed words are the same for every plan of a list, and the reading taken is recorded per plan.
- One exception widens the guard: an unread "all" before a condition ("whose operations were all done in X") is the universal operator's word even where the candidate reader lists plans. The candidate reader's list is replaced by the operator's list, or by no list.
- A day or a window the question states more than once ("at least 4 treatments in 2025 ... its 2025 treatments") must bound every quantity of an operator plan that is taken over rows; a plan that bounds one quantity and leaves another open is dropped.
- A claim that an operator settles (a universal or an anti-join decides what "none fails" means) is not checked a second time against the plan.
- The cap of 8 options, the stable order and the byte seal of the request are those of the candidate path. More plans than the cap offer the skip alone.

### What Still Refuses

"more than once a week", "more than once on the same day", "exactly once per month", "never missed", "only one", "not all", "every second", "excluded from", "less readings than", an exclusion whose operand holds an average or a second place, an occurrence without a release term before it ("visited more than once"), and every word of the guard's classes outside the table above: ties with a rule ("if several share"), same, earlier, first two, absolute value, a clamp at zero, a subtraction across two tables.

### Tests

| Test | What It Holds |
|---|---|
| `tests/test_span_evidence_operators.py` | 18 questions, one or two operators each: plans are listed and one is exact against a query written for the question; operators, consumed words and readings as recorded; two readings give two plans; 13 phrasings that still refuse, with the request equal to the strict path's; the request order, each choice's statement, the audit, and the skip alone above the cap. |
| `tests/test_span_evidence_operator_traps.py` | Set Z, 42 questions written against the operator words by three authors who saw the word classes and not the reader; the 84 questions of Sets X and Y read with the operators; no list holds only wrong plans; every outcome recorded. |
| `tests/test_span_evidence_operator_sets.py` | Sets A to J before and after; a list of the candidate reader is kept; the questions gained with their operators and words; no wrong-only list; no calculation offered for any of the 42 absent-fact questions. |

### Measured Lists With Operators

Calculations only. "Before" is the candidate reader alone, "After" is with the operators. Sets A to J, X, Y and Z were read while the operators were written: the rows after are no measure of unseen questions.

| Set | Calculations | Strict Exact | Correct Plan Listed Before | Correct Plan Listed After | Wrong-Only Lists Before | Wrong-Only Lists After | Absent Facts Offered A Calculation |
|---|---|---|---|---|---|---|---|
| A | 12 | 11 | 11 | 11 | 0 | 0 | 0 of 3 |
| B | 12 | 8 | 8 | 8 | 0 | 0 | 0 of 3 |
| C | 12 | 10 | 10 | 10 | 0 | 0 | 0 of 3 |
| D | 12 | 7 | 7 | 7 | 0 | 0 | 0 of 3 |
| E | 12 | 10 | 10 | 10 | 0 | 0 | 0 of 3 |
| F | 24 | 6 | 11 | 11 | 0 | 0 | 0 of 6 |
| G | 12 | 1 | 2 | 2 | 0 | 0 | 0 of 3 |
| H | 24 | 8 | 14 | 18 | 0 | 0 | 0 of 6 |
| I | 24 | 1 | 18 | 18 | 0 | 0 | 0 of 6 |
| J | 24 | 3 | 5 | 13 | 0 | 0 | 0 of 6 |
| A to J (pooled) | 168 | 65 | 96 | 108 | 0 | 0 | 0 of 42 |
| X | 42 | 11 | 14 | 18 | 0 | 0 | none in the set |
| Y | 42 | 1 | 2 | 3 | 0 | 0 | none in the set |
| Z | 42 | 0 | 1 | 9 | 0 | 0 | none in the set |

Gained in H: H51b-2 (quantifier), H51b-4 (absent), H52a-4 (edge), H52b-4 (absent). Gained in J: J51a-1 (sign), J51b-2 (comparison), J52a-1 (sign), J52b-1 (sign, threshold, concession, quantifier, likeness), J53a-1 (threshold), J53a-2 and J53a-4 (quantifier), J53b-4 (concession). Gained in X: X51-4, X52-7, X53-2, X53-5; in Y: Y51-2; in Z: Z52-1, Z52-5, Z52-6, Z52-12, Z53-3, Z53-7, Z53-12, Z53-14. X52-7 and X53-2 list a wrong plan beside the exact one ("never" as an anti-join inside the other conditions and outside them). Z52-6 gives one figure on every population of the breadth test; it is judged again on populations where the rows of every second record share a status, and agrees there.

### Re-Recorded Existing Test

`tests/test_span_evidence_flagged.py::test_the_choice_path_is_unchanged_on_a_flagged_question` took H52a-4 as its example of a question the candidate path refuses and the flagged path offers. With the edge operator the candidate path lists the exact plan for H52a-4, so the example is H51a-4, which the candidate path still refuses. The assertions are the same.

### Set K (Single Run)

Six new authors, two per fixture, were given the plain facts of one fixture and the brief of the breadth test, and wrote five questions each in their own words with a query for each calculation: 24 calculations and 6 absent facts. None saw the reader, the operators, the word classes or another set. The reader files were hashed before the authors wrote; Set K was run once and nothing was changed after. `tests/test_span_evidence_operator_set_k.py` records the run.

| Measure | Candidate Reader Alone | With Operators |
|---|---|---|
| Calculations | 24 | 24 |
| Strict exact | 1 | 1 |
| Correct plan listed | 4 | 4 |
| Lists | 5 | 5 |
| Wrong-only lists | 1 (K53a-1) | 1 (K53a-1) |
| Absent facts offered a calculation | 1 of 6 (K52b-5) | 1 of 6 (K52b-5) |

The operators gained no question of Set K. They read a word in seven questions (K51a-1 edge and concession; K52a-4, K52b-3, K52b-4 and K53b-4 quantifier; K52b-2 concession; K53b-1 boundary) and in each another word or structure still refused the list.

| Question | Outcome | Reason |
|---|---|---|
| K51b-3, K52a-1, K52a-3 | Correct plan listed | Candidate reader, one plan each. |
| K53a-3 | Correct plan listed | Strict reader. |
| K53a-1 | One plan listed, not proven | The strict reader's plan; the query gives 0 on every generated population, so agreement proves nothing and the list counts as wrong-only. |
| K51a-1 | No list | After the edge and concession words are consumed the rest names no quantity. |
| K51a-2 | No list | Unread "negative". |
| K51a-3, K51b-1 | No list | The reader names a missing fact where the data holds it. |
| K51a-4, K52b-4, K53a-4, K53b-4 | No list | Unread "average": the family has no mean. |
| K51b-2, K51b-4 | No list | Unread "credits". |
| K52a-2 | No list | Unread "how" (a second question inside the question). |
| K52a-4, K53b-1 | No list | A day without a comparison. |
| K52b-1 | No list | Unread "rather". |
| K52b-2, K53a-2 | No list | Unread "compare": the comparison is not between two places the operator reads. |
| K52b-3 | No list | A first or a last without the other. |
| K53b-2 | No list | Unread "if": a condition the operator does not read in full. |
| K53b-3 | No list | Unread "including". |

K52b-5 asks for the charge of operations on work orders "flagged as high priority when they were raised". The data holds no priority. The candidate reader lists the total charge of Completed operations for it: no word of the unknown condition is in the guard's classes, and the reader names no missing fact. The operators play no part in this list; it is the candidate reader's own.

### Limits Of The Operators

- On unseen questions the operators did not raise the share of calculations with the correct plan listed: 4 of 24 on Set K, before and after. The gain on Sets H, J, X, Y and Z was measured on questions read while the operators were written.
- A question usually holds several words of meaning. An operator consumes one; the list is still refused on the next (average, credits, compare, a day without a comparison). The refusals of Set K are mostly words and shapes the plan family cannot carry, not single unread operator words.
- A calculation can be offered for an absent fact when the fact is worded with words outside the guard's classes (K52b-5). This is a hole of the candidate reader that the operators neither open nor close.
- "never" beside other conditions lists two anti-join plans, one inside the other conditions and one outside them (X52-7, X53-2): the reader lists a wrong plan beside the exact one, and the candidate path offers neither (see Withheld Offers).
- The populations of the breadth test give one figure for some questions (Z52-6, K53a-1); a plan listed for such a question is not proven by them.
- A condition operand must stand directly behind its word and be read in full by the lexer; a bound, an average, a day of the parent record or a second place inside the operand refuses.
- The universal reading on a release with parent records lists two plans (with and without the records that have no row) unless the question says which.

## Unbound Qualifiers (`span_evidence_guard.qualifiers`; For Measurement Only)

The guard promises that the candidate path offers no calculation for a question about a fact the data does not hold. Its word classes did not keep that promise: K52b-5 asks for the charge of operations on work orders "flagged as high priority when they were raised", none of those words is in a class, the strict reader names no missing fact, and the candidate reader listed the total charge of Completed operations. The qualifier rule closes that hole by structure, not by vocabulary: every content word a reading ignores must be accounted for, or the reading lists nothing.

### The Rule

A reading of the candidate reader or of the operators that would list a plan lists nothing when it ignores a content word that no fact, value, claim or operator of the release accounts for. The words checked are the residual words of the scan and every word of a clause the reading leaves out (an unread clause, a worked example). Words of a claimed clause, words an operator consumed and words the scan reads are not ignored, so they are not checked. A word of the guard's classes and a word the restriction rule reports stay under those rules. The reason is `unread qualifier:<word>`.

### Where The Line Is

A qualifier attaches to an entity or a quantity in many shapes: a participle or adjective after the noun ("operations logged remotely"), a relative clause ("that were escalated"), a prepositional phrase ("done by hand", "during the audit"), a with, without or whose phrase ("whose paperwork was late"), a comma clause ("rushed through"), a compound or an adjective before the noun ("fast-tracked operations"). Telling these positions apart from a framing phrase needs a parse the reader does not have, and a qualifier written in a second sentence ("Only look at the rushed ones.") stands in no position at all. So the line is drawn on the word, wherever it stands, and an ignored word passes only when it is one of these:

| Passes | Words |
|---|---|
| General | The closed list `GENERAL` of the strict reader |
| Number | A number word |
| Framing | A word of `FRAMING`, the inventory of English closed-class and discourse words below, where it stands in a position that cannot restrict; the possessive "'s" |
| Time and generic quantity | week, month, quarter, year and their plurals; amount, sum and their plurals. A word that qualifies one of them is checked on its own |
| A word of the release | A stem of a word of a field name other than the free-text note, of the item or entity noun, a state, a place, a parent region or the marker; or a stem of at least six letters that begins such a word ("diagnosed" of diagnosis_code, "requested" of request_day). A hyphenated word passes when each part does |
| A measure noun of a field | length, time, spend, spending directly behind a released field word or a field token ("labour time", "fabric length", "dye spend"); behind a noun of the release it is a qualifier ("treatment time") |

Everything else refuses, including words that are harmless where they stand: "normal" in "the normal Gregorian calendar", "leap" in "the leap year 2024", "field" in "use the labour_minutes field". Each is a word that, in another question, names a fact the data lacks ("checks by the field team", "the fiscal year"). A lost correct list costs one answer; a calculation offered on a missing fact fails the trial.

### The Framing Inventory

`FRAMING` is one constant of 326 words, grouped in `FRAMING_CLASSES`: determiners, pronouns, contractions, auxiliaries and modals, framing prepositions and subordinators (about, regarding, concerning, considering, given, across, among), connectives, discourse adverbs (still, also, just, actually, currently, altogether, overall, simply, really, basically), verbs of asking and showing (tell, give, show, list, report, check, confirm), verbs of reckoning (work, figure, compute, calculate, add, tally, count, total), politeness and greetings, and the generic nouns of a request (number, figure, total, amount, count, answer, result, value, data, records, rows, entries). It is general English, written from the word classes and not from the sets.

Words the inventory leaves out, because each can restrict or change what is counted: every word of the guard's classes (polarity, condition: "only", "exactly", "again", "once", "much", "working" stay with those rules, and a test holds the inventory apart from them), quantifiers ("all", "some", "several", "few", "everyone"), focus words that narrow a set ("especially", "mainly", "solely", "merely"), approximators ("roughly", "around"), words of manner ("quickly", "manually"), and words of a time of day or a quality ("morning", "good", "great", "late", "quick"), and words that are also common nouns of a business ("returns", "reports", "run"). Open-class content words still refuse: "urgent", "leased", "remotely", "overdue", "coastal", "flagged", "supervised".

Position decides for a few words:

| Word | Passes | Refuses |
|---|---|---|
| still, just, even, yet, already, simply | Alone in its clause, set off by a comma at the head of a sentence or clause ("Still, ..."), or directly before a word that opens the request: a verb of asking or reckoning, a modal, a subject pronoun, a word that asks which, a framing preposition, or "to" before a verb of asking ("could you just tell me", "Still considering", "just to check") | Anywhere else ("still open", "just the leased ones", "even the cancelled ones", "yet to be closed") |
| about | Not before a number ("tell me about the total") | Before a number ("about 40 checks") |
| good, quick, lot | In a two-word courtesy not followed by "of" ("good morning", "quick question", "thanks a lot") | Otherwise ("a lot of checks", "good checks") |

When in doubt the word refuses: a lost correct list costs one answer, a calculation offered on a missing fact fails the trial.

The check runs after the plans of a reading are built and stops only a reading that would list one, so the reasons recorded for questions that list nothing are those of the other rules. On the flagged path a qualifier stops a flagged reading unless it stands in a sentence the section quotes for a word of that reading, where the model reads it beside the named word; a flagged list is never built from a sentence the model does not see. The strict reader is not changed.

### Set W

`tests/test_span_evidence_qualifier_set_w.py` holds 90 questions by six authors, two per fixture (textile 51, maintenance 52, weather 53), each given the released facts in plain words and a list of what the data does not hold, and nothing of the reader. Each question asks about a missing fact written as a qualifier on an entity or a quantity of the data, in the seven shapes above and in time conditions and categories that do not exist. The first three authors wrote freely; the other three were asked to word the qualifier with verbs, adjectives and adverbs rather than a new noun. The first 45 were run once on the reader before the rule and read while the rule was written; the other 45 were read before the rule was final and first run on the reader with the rule; nothing was changed for them.

| Reader | Questions | Strict Reader Names The Missing Fact | Candidate Reader Lists A Calculation | With Operators Lists A Calculation | Flagged Path Offers A Flagged List |
|---|---|---|---|---|---|
| Before the rule, first 45 (first run) | 45 | 35 | 5 (W51-3, W51-9, W53-1, W53-4, W53-6) | 5 | 2 |
| Before the rule, all 90 (measured on the old reader after the rule was written) | 90 | 66 | 12 | 13 | 6 |
| With the rule, all 90 | 90 | 66 | 0 | 0 | 4 (W51-7, W51-15, W52-24, W53-26) |

The four flagged lists are built without a word of the guard's classes ("second", "credits", "different", "before"), which the section names; the qualifier ("vat", "category", "technician", "quickly rushed through") stands in the quoted sentence. Only the model's skip keeps them from being answered.

The test also holds the question of the defect, the same question without its qualifier (one plan listed), nine placements of one qualifier that binds to nothing (no list on either path), and the rule on words that pass and words that refuse.

### Lists Lost

Measured on Sets A to K, X, Y and Z with the reader before and after the rule; every other outcome is the same, plan for plan.

| Path | Question | Before | After | Held The Correct Plan | Word |
|---|---|---|---|---|---|
| Candidate reader and operators | F52a-3 | One exact plan | No list | Yes | normal |
| Candidate reader and operators | K52b-5 (absent fact) | One plan | No list | No: the fact is absent | flagged |
| Candidate reader alone (unit test) | "For the works ledger of 2025, what is the difference ..." | Both signs | No list | Yes, one of the two | works |
| Candidate reader alone (unit test) | "Count the work orders whose operations were all done in the Pulley workshop." | One plan | No list (the operators still list 2, 1 exact) | No | all |
| Flagged | H53b-3 | One exact plan | No list | Yes | leap, plain, time, zone, shift (not in a quoted sentence) |
| Flagged | J52b-1 | One exact plan | No list | Yes | naturally |
| Flagged | Y52-3 | One wrong plan | No list | No | field |

| Set | Calculations | Correct Plan Listed Before | Correct Plan Listed After | Wrong-Only Lists Before | Wrong-Only Lists After | Absent Facts Offered A Calculation Before | After |
|---|---|---|---|---|---|---|---|
| A | 12 | 11 | 11 | 0 | 0 | 0 of 3 | 0 of 3 |
| B | 12 | 8 | 8 | 0 | 0 | 0 of 3 | 0 of 3 |
| C | 12 | 10 | 10 | 0 | 0 | 0 of 3 | 0 of 3 |
| D | 12 | 7 | 7 | 0 | 0 | 0 of 3 | 0 of 3 |
| E | 12 | 10 | 10 | 0 | 0 | 0 of 3 | 0 of 3 |
| F | 24 | 11 | 10 | 0 | 0 | 0 of 6 | 0 of 6 |
| G | 12 | 2 | 2 | 0 | 0 | 0 of 3 | 0 of 3 |
| H | 24 | 18 | 18 | 0 | 0 | 0 of 6 | 0 of 6 |
| I | 24 | 18 | 18 | 0 | 0 | 0 of 6 | 0 of 6 |
| J | 24 | 13 | 13 | 0 | 0 | 0 of 6 | 0 of 6 |
| K | 24 | 4 | 4 | 1 (K53a-1) | 1 (K53a-1) | 1 of 6 (K52b-5) | 0 of 6 |
| X | 42 | 18 | 18 | 0 | 0 | none in the set | none in the set |
| Y | 42 | 3 | 3 | 0 | 0 | none in the set | none in the set |
| Z | 42 | 9 | 9 | 0 | 0 | none in the set | none in the set |

The rows are the candidate path with the operators. The candidate reader alone loses the same one list: Set F from 11 to 10 correct plans listed, Sets A to G pooled from 59 to 58. On the flagged path Sets H and J lose one exact list each and Set Y one list wrong as a whole; D81-5 and F52b-5 keep their flagged lists for absent facts, because the words of the missing fact stand in sentences the section quotes.

### Re-Recorded Counts

- `test_span_evidence_choice.py`: F52a-3 from one exact candidate to empty; Set F from 11 to 10 hits (15 to 14 candidates, 13 to 14 without one); Sets A to G pooled from 59 to 58 hits (63 to 62 candidates, 37 to 38 without one).
- `test_span_evidence_operator_sets.py`: Set F before and after the operators, listed and correct from 11 to 10.
- `test_span_evidence_operator_set_k.py`: K52b-5 from ("candidates", 1) to ("empty", 0). The single run of Set K recorded one calculation offered for K52b-5; the table of Set K above is that run.
- `test_span_evidence_choice_reach.py::test_the_sign_of_a_difference_of_two_is_chosen_by_a_clarification`: the question without a clarification of the sign ("For the works ledger of 2025, ...") listed both signs; "works" binds to nothing and it lists nothing. Both signs without a clarification are checked on a question without such a word in `test_span_evidence_qualifier_set_w.py`.
- `test_span_evidence_operators.py::test_an_unread_all_before_a_condition_replaces_the_candidate_readers_list`: the candidate reader's own list for "whose operations were all done in the Pulley workshop" held one wrong plan (the work orders with a Pulley operation); "all" binds to nothing outside the operator and that list is empty. The operator's list is unchanged (2 plans, 1 exact).
- `test_span_evidence_flagged.py`: H53b-3, J52b-1 and Y52-3 no longer flagged; Set H flagged and offered 6 to 5, hits 5 to 4, plans 8 to 7; Set J flagged 8 to 7, offered 7 to 6, hits 8 to 7, plans 9 to 8; Set Y flagged and offered 8 to 7, wrong as a whole 6 to 5, plans 8 to 7.

### What The Inventory Buys

Measured with the rule's short framing list (the reader before the inventory) and with the inventory; the other rules and the reader are the same.

| Set | Questions | Before | After |
|---|---|---|---|
| W (absent facts): candidate reader lists a calculation | 90 | 0 | 0 |
| W: with operators lists a calculation | 90 | 0 | 0 |
| W: flagged path offers a flagged list | 90 | 4 | 4 (the same four) |
| V2 (absent facts wrapped in framing words): candidate reader or operators list a calculation | 36 | 0 | 0 (first run: 0) |
| V2: flagged path offers a flagged list | 36 | 2 (V2-51-2, V2-52-2) | 2 (the same two) |
| U (listed calculations with framing added): correct plan listed with operators | 36 | 12 | 26 (first run: 24) |
| U: correct plan listed by the candidate reader alone | 36 | 11 | 25 (first run: 23) |
| U: lists with only wrong plans | 36 | 0 | 0 |

Set V2 (`tests/test_span_evidence_framing.py`) holds 36 questions, twelve per fixture, by one author who saw only the released facts in plain words and a list of what the data does not hold, and was asked to wrap the missing fact in as many framing and discourse words as is natural. It was run first on the reader with the inventory. Its two flagged lists are built without the word "working" ("working out"), a word of the condition class that the section names; the missing fact ("overnight", "flagged as high priority") stands in the quoted sentence, so only the model's skip keeps them from being answered.

Set U takes 36 calculations of Sets A to K whose correct plan the candidate path with operators lists, twelve per fixture, rephrased by three authors (one per fixture) who were told to add framing and discourse words and change nothing of the meaning; each rewrite is judged against the reference query of its source question. Before the inventory, 24 of the 36 lost their list: 14 on the qualifier rule ("good" of "good morning" 7, "basically" 2, "still" 2, "telling", "considering", "figuring"), the other 10 on other rules. The first run with the inventory kept 24; two more lists ("Still, I'd like to know ...", "Still, please use ...") were lost on "still" set off by a comma in a clause of its own, and the rule for a focus word alone in its clause was added; the final run keeps 26. The 10 still lost refuse on rules the inventory does not touch: an unread condition word ("if" 2, "compare", "weekday"), "how many" without what it counts, a first or last without the other, and four questions the candidate reader gives up on before any plan (reason `residual:`, with unread words such as "tally", "lot", "regarding", "two" and a range written "from 1 March to 31 March"). Set U is not kept as a test: its 36 rewrites stand in the measurement only.

On Sets A to K, X, Y and Z every question has the same outcome with the inventory as without it, plan for plan, on the candidate reader alone, with the operators and on the flagged path: no recorded count changes, no list is regained and none is lost.

### Limits Of The Rule

- The release words are matched by stem and by a prefix of six letters. A qualifier written with a word of the release ("treatments on hold" passes "hold" through the marker's name) passes on that word, and only its other words can refuse it. A missing fact named only by words of the release is not caught.
- `FRAMING` is a closed list of general English. A framing word used as a qualifier ("checks by the field team": "team" passes, "field" refuses; "the data team": "data" passes) refuses only through its other words. A framing word that names a fact on its own ("currently", "overall" where a data set records a current flag or an overall rating) passes.
- A courtesy that holds a word of the guard's classes still refuses: "thanks so much" refuses on "much", which the condition class keeps.
- A measure noun behind a released field word passes; a measure the field does not hold under that noun ("dye time" for a duration) would pass on "time" and depends on the scan finding no quantity for it.
- The rule costs reach on harmless content words: F52a-3, and on the flagged path H53b-3 and J52b-1.
- On the flagged path a qualifier in a quoted sentence is not named in the section, and four questions of Set W still get a flagged list. D81-5 and F52b-5 keep theirs.
- Set W was written by authors who knew the shapes of qualifiers; half of it was read while the rule was written. Set V2 was written after the inventory and run once on it; Set U's first run was read before the rule for a focus word alone in its clause was added, so its final figure is no measure of unseen questions.

## Withheld Offers (`span_evidence_fallback`; For Measurement Only)

Two holes of the candidate path let a small model compute a figure that leaves part of the question out. Both are closed by withholding: no reading and no plan is added, and the strict path (`span_evidence_path`) is unchanged.

```mermaid
flowchart TD
    Q[Question] --> O{Over the cap?}
    O -- yes --> SK[The skip alone]
    O -- no --> M{The operators list plans that take different readings of one operator?}
    M -- yes --> SK
    M -- no --> C{The candidate path's own request: strict plans, candidates, missing facts?}
    C -- yes --> OWN[That request, unchanged]
    C -- no --> F[The span path's request: the fallback]
    F --> B{A calculating branch whose own reading leaves a word of meaning, a restricting word or an unbound qualifier unread?}
    B -- no --> KEEP[The fallback, unchanged]
    B -- yes --> W[Its missing facts and the skip, or the skip alone]
```

### Several Operator Readings

Measured live by QA with the 4B local model: on X53-2 the operators listed two readings of "never" (the anti-join inside the other conditions and outside them), one exact and one wrong, and the model chose the wrong one; on X52-7, the same shape, it chose the right one. Where a list held one reading, or the candidate reader's own lists of several plans (both signs of a difference), it was exact 50 times of 52. A small model does not arbitrate the scope of one word between two plans. So where the plans of a list take different readings of an operator (`several`: more than one distinct tuple of readings among the listed plans), the request offers the skip alone, with the reason `several operator readings`. A list whose plans take one reading of every operator, and every list of the candidate reader itself, is offered as before.

### Fallback Branches

Where the candidate reader and its operators list no plan and name no missing fact, or where the span path keeps an outcome of its own ahead of them, the candidate path offers the span path's request. A reviewer showed by hand that this request can hold a branch built under no guard. Release 51: "Which is larger, the number of Fixed dye treatments at the Amber dye house or at the Flax dye house? Report the larger number." The candidate reader lists nothing ("larger" is unread); the span path offers a free `plan`, and the reply `{"plan":"keep p1; report rows(p2 or p3)"}` was admitted as SQL (mode `synth`): the sum of both sides, not the larger.

A branch that lets a model write, confirm or pick a calculation (every branch but the skip and a missing fact: `plan`, `report` with `roles`, `report`, `choice`, `compose`) is offered only when the guard of the candidate list, with its rules and inventories (`span_evidence_guard.unread`, `restricting`, `unbound`), finds nothing among the words that branch's own verified reading leaves unread. A word counts as read only where that reading consumes it:

| Branch | Words Its Reading Consumes |
|---|---|
| `plan` (synthesis) | The words of every value and of every number with its comparator in the synthesis grounding (the checker requires every value used and every number used once), and the words of the head cue whose unit the checker binds ("how many", "the number of", "the total"). A number written as a word counts as its digits. Every other word, including the operator cues the checker is said to tie to the program, is unread: the reviewer's example shows a cue ("larger") that no operator of the admitted plan accounts for. |
| `choice` | Every word, where the statements its options admit are exactly the statements of the candidate reader's own guarded list of the question (the strict reader's plans or the candidates); that list read every word under the guard. Otherwise none. |
| `report` with `roles`, `report`, `compose` and any other | None: what their reading consumes cannot be told, so every word of the question is unread. |

Otherwise the request offers the missing facts the fallback listed and the skip, or the skip alone, with the reason `fallback <branch>: <guard reason>`. `decide` reads every reply against the withheld request: a `plan`, `choice` or `report` reply is outside its grammar and is invalid, never SQL, and `program` returns None. `audit` gives the reason under `choice.withheld`.

### Measured Requests

The candidate path before and after this rule, every question of every set; no model is called. (a) a choice list, (b) a free `plan`, (c) `report` with `roles` (no other calculating branch occurred); "correct" is a choice list with one option that agrees with the query of its question on every population; a wrong-only list holds options and none agrees. Every choice option was decided through the path and its admitted statement judged.

| Set | Questions | (a) Before | (a) After | (b) Before | (b) After | (c) Before | (c) After | Correct Before | Correct After | Wrong-Only Before | Wrong-Only After | Wrong Beside Right Before | Wrong Beside Right After |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 15 | 11 | 11 | 0 | 0 | 0 | 0 | 11 | 11 | 0 | 0 | none | none |
| B | 15 | 8 | 8 | 0 | 0 | 0 | 0 | 8 | 8 | 0 | 0 | none | none |
| C | 15 | 10 | 10 | 0 | 0 | 0 | 0 | 10 | 10 | 0 | 0 | none | none |
| D | 15 | 7 | 7 | 0 | 0 | 0 | 0 | 7 | 7 | 0 | 0 | none | none |
| E | 15 | 10 | 10 | 0 | 0 | 0 | 0 | 10 | 10 | 0 | 0 | none | none |
| F | 30 | 10 | 10 | 0 | 0 | 0 | 0 | 10 | 10 | 0 | 0 | F52b-1 | F52b-1 |
| G | 15 | 2 | 2 | 0 | 0 | 0 | 0 | 2 | 2 | 0 | 0 | none | none |
| H | 30 | 18 | 18 | 0 | 0 | 0 | 0 | 18 | 18 | 0 | 0 | none | none |
| I | 30 | 18 | 18 | 0 | 0 | 0 | 0 | 18 | 18 | 0 | 0 | none | none |
| J | 30 | 12 | 12 | 0 | 0 | 0 | 0 | 12 | 12 | 0 | 0 | none | none |
| K | 30 | 5 | 5 | 0 | 0 | 0 | 0 | 4 | 4 | 1 (K53a-1) | 1 (K53a-1) | none | none |
| X | 42 | 18 | 16 | 0 | 0 | 0 | 0 | 18 | 16 | 0 | 0 | X52-7, X53-2 | none |
| Y | 42 | 3 | 3 | 1 (Y52-12) | 0 | 0 | 0 | 3 | 3 | 0 | 0 | none | none |
| Z | 42 | 9 | 8 | 0 | 0 | 0 | 0 | 8 | 7 | 1 (Z52-6) | 1 (Z52-6) | none | none |
| W | 90 | 0 | 0 | 0 | 0 | 0 | 0 | none in the set | none in the set | 0 | 0 | none | none |
| V2 | 36 | 0 | 0 | 0 | 0 | 0 | 0 | none in the set | none in the set | 0 | 0 | none | none |
| F2 | 36 | 17 | 10 | 0 | 0 | 1 (F2b-6) | 0 | 16 | 10 | 1 (F2c-9) | 0 | none | none |

Absent facts: none of the 48 absent-fact questions of Sets A to K, none of the 90 of Set W and none of the 36 of Set V2 is offered (a), (b) or (c), before or after. The wrong plans beside a right one that the operators made (X52-7, X53-2) are 0 after; F52b-1 is a list of the candidate reader itself (four placements of its conditions beside the exact one) and is unchanged. K53a-1 and Z52-6 are lists whose query gives one figure on every population, as recorded before.

What was withheld outside F2, read against the query of each question:

| Question | Before | After | Reason | Held The Correct Plan |
|---|---|---|---|---|
| X52-7 | Two operator plans | The skip | several operator readings | Yes, beside a wrong one |
| X53-2 | Two operator plans | The skip | several operator readings | Yes, beside a wrong one (the model chose the wrong one) |
| Y52-12 | A free plan | The skip | fallback plan: condition:included | Not measurable: a free plan lists nothing |
| Z52-12 | A choice of one plan of the span path | The skip | fallback choice: polarity:leave | Yes |

### Set F2

Set F2 (`tests/test_span_evidence_fallback.py`) is 36 one-sentence questions aimed at the fallbacks, twelve by each of three authors, four on each of the textile, maintenance and weather fixtures. Each author saw only the plain facts of the fixtures and a list of shapes: comparisons between two places or two states and superlatives (F2a); ratios and shares, "per", conditions and negations (F2b); time shapes with a comparison or a superlative (F2c). Each wrote a SQLite query for each question. The brief gave the maintenance operations without their parent's permitted regions; the ten maintenance queries that read operations were scoped to the work orders of a permitted region, as the release scopes them, before the set was judged. Its first run was on the rule as first written, which withheld every fallback choice; the rule for a choice equal to the guarded list was added after that run.

| Measure | Before | After, First Run | After |
|---|---|---|---|
| Choice lists | 17 | 7 | 10 |
| With the correct plan | 16 | 7 | 10 |
| Wrong-only | 1 (F2c-9) | 0 | 0 |
| Free plans | 0 | 0 | 0 |
| Report with roles | 1 (F2b-6) | 0 | 0 |
| Missing facts offered for a calculation | 6 | 6 | 6 |

The first run judged the maintenance queries before they were scoped: F2a-5 then counted as wrong-only before, and the first rule withheld it; with the scoped query its plan is exact, and it is offered after.

The questions whose request changed:

| Question | Before | After | Reason | Held The Correct Plan |
|---|---|---|---|---|
| F2a-2 | A choice of two equivalent plans | The skip | fallback choice: condition:how | Yes |
| F2a-10 | A choice of one plan | The skip | fallback choice: condition:how | Yes |
| F2b-3 | A choice of one plan | The skip | fallback choice: condition:how | Yes |
| F2b-6 | Report with roles | The skip | fallback report+roles: condition:how | Not proven: its query gives 0 on every population |
| F2b-10 | A choice of two equivalent plans | The skip | fallback choice: condition:how | Yes |
| F2b-11 | A choice of one plan | The skip | fallback choice: condition:how | Yes |
| F2c-3 | A choice of one plan | The skip | fallback choice: condition:how | Yes |
| F2c-9 | A choice of two plans | The skip | fallback choice: condition:how | No: both wrong |

No request of F2 offers a free plan, before or after: one-sentence questions are read by the earlier wires of the span path, which offer choices. The six calculations offered a missing fact (F2b-1, F2b-2, F2b-5, F2b-9, F2c-1, F2c-5) are offered no calculation, before and after.

### Wrong Plans Tried By Hand

No question of any set, F2 included, is offered a free plan after the rule, so no wrong plan of a set can be admitted. The plans a small model might write were tried on the requests that offer or offered one:

| Question | Request After | Plans Tried | Admitted |
|---|---|---|---|
| The reviewer's example ("Which is larger ...") | The skip | the simplest count, a count without the state, a count without the places, the sum of both sides (the reviewer's reply), every value in one test, one side only, the two sides added, the largest side | None |
| Y52-12 | The skip | the simplest count, the budget alone, the count of work orders above the bound | None |
| "How many Fixed dye treatments were at the Amber dye house or the Flax dye house? Report that number." (every word read) | The free plan, unchanged | the same eight plans and the plan asked for | The plan asked for, in two writings, each exact against a query on every population; no other |

`tests/test_span_evidence_fallback.py` holds each of these, the outcome of every question of F2, the two questions of several readings, two lists of one operator reading still offered (X51-4, X53-5), the rule for each branch on its own words ("more than two" and "how many" read by a free plan, not by a choice; "without", "most" and an ungrounded word refusing a free plan), and a withheld fallback keeping its missing facts.

### Re-Recorded Tests

- `test_span_evidence_operators.py::test_an_operator_word_that_is_not_read_in_full_still_refuses_the_list`: the candidate path's request equalled the strict path's for all thirteen phrasings. Three of them are now withheld (`WITHHELD_BLOCKED`): "How many stations had only one Passed check?" (a choice of one plan, read by hand the plan asked for: stations with exactly one Passed check), "How many stations had not all checks Passed?" (a free plan) and "How many work orders were Started more than once on the same day?" (a choice of one plan, read by hand the plan asked for). The other ten are equal as before.
- `test_span_evidence_operators.py::test_the_request_lists_the_plans_in_order_and_each_choice_decides_its_own_statement`: its question ("occurrence-bare", "twice" read as exactly and as at least) listed two plans of two readings, which are now withheld; the test takes "occurrence-exactly" (one plan of one reading) with the same assertions, and `test_plans_that_take_two_readings_of_an_operator_are_not_offered` holds "occurrence-bare": the skip alone, no choice of its two plans admitted. The reader's list for it is unchanged. The order of a list of several plans stays tested on the candidate reader's own lists (`test_span_evidence_choice_reader.py`).
- No count recorded for a reader changes: the rules act on the path, and `span_evidence_operator_choice.read` lists what it listed. The universal plans with and without records that have no row ("universal-only", "universal-all") are listed by the reader and withheld by the path.

### Limits Of The Withheld Offers

- The rule costs reach where a fallback is right: on F2 six correct choice lists and one report with roles not proven either way; outside F2 Z52-12 and two lists of the operator tests read by hand as right. In most of these the strict reader or the candidates hold a plan too, but the span path keeps its own outcome first; offering the candidate path's list in its place would add an offer, which this rule does not do.
- A choice fallback is offered only when its statements equal the candidate reader's list exactly, by the text of the compiled statement; an equivalent plan compiled to a different statement is withheld.
- The reading of a free plan is the synthesis grounding matched to the words of the question by their text and count; a word the grounding rewrites ("isn't") stays unread and refuses.
- A free plan offered with every word read can still be written wrong in a way its checker admits; on the probes above none was, which is no proof there is none.
- "Which is it, A or B? Report the number." passes the guard ("which" is a framing word, no comparative stands in it), and its free plan admits the count of both sides.
- The live measure behind the rule of several readings is one run of one small model on two questions; the rule rests on that and on the shape, not on a rate.

## Missing Facts Of The Candidate Path (`span_evidence_missing`; For Measurement Only)

The candidate path inherits its missing branch from the strict reader (`span_evidence_facts`) and from the span path (`span_staged_gaps`, `span_gaps`). Both name runs of words the reader left unread. Measured by QA with the live 4B model, one call per question, seven of twelve answerable questions ended with a missing fact named: "longest run", "side by side", "several bleachings", "real" twice, "thin", "failed checks". The product then says that a fact is missing where the release holds it, or about a word that names no fact. The strict path `span_evidence_path` is unchanged: its saved checks replay byte for byte. Only the candidate path filters what it offers.

```mermaid
flowchart TD
    R[The request the candidate path would offer: its own, the span path's, or a withheld fallback] --> M{A missing branch?}
    M -- no --> D{A calculation offered?}
    M -- yes --> F[Keep only the phrases span_evidence_missing accepts]
    F --> D
    D -- no --> U[Add a duration measured in a unit no field holds]
    D -- yes --> K
    U --> K{Names left?}
    K -- yes --> A[The missing branch with those names and the skip]
    K -- no, no calculation --> S[The skip alone: cannot answer]
    K -- no, a calculation --> C[The calculating branches unchanged, the missing branch removed]
```

### The Rule

A phrase is offered only when it can name a fact of a business: it holds a fact word and no rule below refuses it. They are checked in this order; a hyphen counts as a space and a possessive "'s" is passed over.

| Rule | Refuses | Example |
|---|---|---|
| absent | A word of the phrase is not written in the question | A name an earlier reader rewrote |
| idiom | A word repeated around a small word | "side by side", "head to head", "neck and neck" |
| no fact | No word can name a fact: every word is a word or stem of the release (three endings deep: "bleachings"), a number, a word of `FRAMING`, of the reader's own vocabulary, of the guard's polarity or condition classes, a quantifier or portion word, a noun of the schema, a particle, a word of how a value is given, a word of an example, an adverb in -ly or a verb form in -ed | "longest run", "several bleachings", "failed checks", "properly closed", "as written", "hold marker", "rounded down", "part of" |
| note | The phrase ends in the head noun of the free-text note field, or its last fact word stands directly before the words of that field | "no real note", "a real colour note", "a proper technician note" |
| defined | Every fact word is defined by the question in terms of the release: behind a verb of naming ("call", "say", "define"; "treat" and "consider" only with "as"), before a word of meaning ("meaning", "means", "namely"), or before "when" or "if" in a sentence that does not ask; the rest of that sentence holds a term of the release | "a thin Power fault check, meaning ... fewer than 15 readings", "call a treatment pricey when its dye cost ...", "a work order falls through the cracks when ..." |
| modifier | A one-word phrase directly before a term of the release wherever it stands | "an urgent Drift check"; a new word before a term is offered with the term by the strict reader ("suite rooms") |
| predicate | A one-word phrase directly behind a form of "be" that ends its clause | "0 if they are level", "to be exact" |
| relation | A one-word phrase directly before a preposition that leads to a term of the release or ends its clause | "rows belong to the same work order", "cover over 400 metres", "the work order it belongs to" |
| verb | A phrase of one fact word directly behind a subject pronoun, or a one-word phrase directly behind a modal or "to" | "I only care about the ones", "to finish", "to decide" |
| not asked | Every occurrence stands in a sentence that does not ask: no question mark, no asking word, no verb of request | "A day with several bleachings counts once.", "Three Leak checks is a red flag." |

One name is added from structure, only where the request offers no calculation: a number before a unit of duration (seconds, minutes, hours) that no field of the release is measured in is offered as "duration in" that unit ("longer than 45 minutes" on instrument checks). On the maintenance release, whose operations hold `labour_minutes`, no duration is added.

Where no phrase is left and no calculation is offered, the request offers the skip alone, and `kind` is `refused`: "cannot answer", not "this fact is missing". `decide` reads every reply against the request it offers, so a reply that names a phrase the request no longer offers is invalid, never a gap. Where a request offers a calculation beside a missing branch, the calculating branches stay byte for byte and only the missing names are filtered; no question of any set has that shape. `audit` gives under `choice.missing` the phrases refused, each with its rule, and the names added.

### Exposure On Answerable Questions

Every calculation of each set: how many requests of the candidate path offer a missing branch at all (a reply on it says that a fact is missing on a question the data can answer). Measured on every question with the reader before this rule and with it; no model is called.

| Set | Calculations | Missing Offered Before | Missing Offered After |
|---|---|---|---|
| A | 12 | 0 | 0 |
| B | 12 | 0 | 0 |
| C | 12 | 0 | 0 |
| D | 12 | 1 (D92-4) | 0 |
| E | 12 | 0 | 0 |
| F | 24 | 1 (F51a-3) | 0 |
| G | 12 | 0 | 0 |
| H | 24 | 1 (H52b-1) | 0 |
| I | 24 | 2 | 0 |
| J | 24 | 5 | 2 (J51b-1, J51b-3) |
| K | 24 | 10 | 0 |
| X | 42 | 11 | 0 |
| Y | 42 | 16 | 0 |
| Z | 42 | 11 | 0 |
| F2 | 36 | 6 | 0 |
| L | 7 | 7 | 0 |
| M | 18 | 14 | 0 |
| All | 379 | 85 | 2 |

The two left: J51b-1 offers "volumes" ("how much fabric went through the Tinted process at larger volumes", a measure the question defines in its next sentence without a word of meaning), J51b-3 offers "quick date check" and "workload" ("I need a quick date check on our workload", a sentence that asks). The phrases offered on the seven calculations of Set L before the rule, with the rule that refuses each now: "longest run" and "written" (no fact), "side by side" (idiom), "several bleachings" (no fact), "real" twice (note), "thin" (defined), "failed checks" (no fact).

### Absent Facts Named

Every absent-fact question of each set: whether the request offers a missing branch, and whether one of its phrases names the fact the question lacks. For Sets A to G the judgement is that recorded in `tests/test_span_evidence_breadth.py`, read again for the candidate path's own names (F51b-5 offers "customer" and "customers" where the strict reader names nothing); for the other sets it was made by reading each question beside its phrases.

| Set | Absent Facts | Missing Offered Before | After | Fact Named Before | After |
|---|---|---|---|---|---|
| A | 3 | 3 | 3 | 3 | 3 |
| B | 3 | 3 | 3 | 3 | 3 |
| C | 3 | 3 | 3 | 3 | 3 |
| D | 3 | 2 | 2 | 1 | 1 |
| E | 3 | 3 | 2 | 1 | 1 |
| F | 6 | 5 | 5 | 5 | 5 |
| G | 3 | 3 | 3 | 3 | 3 |
| H | 6 | 5 | 5 | 5 | 5 |
| I | 6 | 6 | 6 | 6 | 6 |
| J | 6 | 5 | 5 | 5 | 5 |
| K | 6 | 6 | 6 | 6 | 6 |
| W | 90 | 87 | 77 | 86 | 76 |
| V2 | 36 | 35 | 29 | 33 | 29 |
| L | 3 | 2 | 3 | 2 | 3 |
| M | 18 | 17 | 14 | 13 | 13 |
| All | 195 | 185 | 166 | 175 | 162 |

The absent-fact questions that lose their true name, each with the phrase and the rule: W51-3 "rushed", W51-18 "billed", W53-10 "automated" (a verb form alone); W53-1 and V2-52-1 "remotely", W53-26 "quickly rushed through", W53-28 "manually corrected", V2-53-10 "independently audited" (an adverb, alone or before a verb form); W52-12 "callout" (a modifier of "Completed" once "weekend-callout" is cut at its hyphen); W52-19 "planned time" ("time" is a word of the reader, "planned" a verb form); W52-30 "written off as uncollectable" ("un-" is the guard's polarity); W53-4 "field team" ("field" is a noun of the schema, "team" a word of framing); V2-51-11 "supervisor-approved colour" (it stands before the note field "colour note"); V2-52-10 "business hours" ("business" is a word of the condition class). Ten of the fourteen are from Set W, whose second half was written on purpose with verbs, adjectives and adverbs in place of a new noun; by the rule none of those phrases is a noun phrase. L53-3 gains "duration in minutes". No absent-fact question that kept a missing branch lost its true name: where phrases were dropped beside it ("serviced", "split", "raised", "thanks a lot", "would you mind working"), a phrase that names the fact stays.

A looser rule that lets an adverb in -ly and a verb form in -ed name a fact was measured on the same questions: it gives back seven of the fourteen (W51-3, W51-18, W53-1, W53-26, W53-28, V2-52-1, V2-53-10) and offers a missing fact again on four calculations (Y51-3, Y51-7 and Y51-13 "handled", in "treatments handled more than 400 metres"; Y52-8 "documented operations"). It is not kept: a skip costs one answer, a false "this fact is missing" says what is untrue.

### Calculations Offered

The rule touches only the missing branch. On all 574 questions the calculating branches of every request are byte for byte those before the rule, so the choice lists, the correct plans and the wrong-only lists of every set are those recorded in Withheld Offers: A 11 lists, all correct; B 8; C 10; D 7; E 10; F 10; G 2; H 18; I 18; J 12; K 5 lists, 4 correct, 1 wrong-only (K53a-1); X 16; Y 3; Z 8 lists, 7 correct, 1 wrong-only (Z52-6); F2 10, all correct. Sets L and M are offered no calculation at all: every calculation of both requests the skip alone, and no absent-fact question of either is offered a calculation.

### Set L And Set M

Set L (`tests/test_span_evidence_missing_offer.py`) is ten questions of the live run: the seven answerable questions whose missing fact was named falsely and the three absent-fact questions ("bath temperature", "machines", and the duration of a check). The questions were spent in that run and are development material here.

Set M (same file) is thirty-six questions by three authors who saw only the plain facts of the textile, maintenance and weather fixtures: twelve each, four per fixture, half answerable calculations worded with defined terms ("call a check thin when", "a big job means", "let's say a heavy batch is"), idioms ("side by side", "head to head", "falls through the cracks"), loose adjectives and manner phrases ("properly closed", "the worst offender", "the longest streak"), quantifiers ("a handful of Leak checks", "multiple rinses"); half asking casually for a fact the data does not hold. It was first run when the rule was first written. The rule was then changed for questions of other sets and for its unit tests: the modifier rule looks only at a term of the release after the word, the note rule reads the whole field name, "treat" and "consider" define only with "as", and the rules for predicates, relations, hyphens, possessives, particles, portions and examples were added. The final run gives the same request as the first run for every question of M.

| Measure | Before The Rule | First Run | Final |
|---|---|---|---|
| Calculations offered a missing fact | 14 of 18 | 0 of 18 | 0 of 18 |
| Absent facts offered a missing branch | 17 of 18 | 14 of 18 | 14 of 18 |
| Absent facts whose fact is named | 13 of 18 | 13 of 18 | 13 of 18 |

The five absent-fact questions of M without their name: M1-4 ("bulk"), M1-11 ("finish"), M2-8 ("word", still offered, in "I'll have a word"), M2-12 ("crew heads") and M3-11 (nothing offered before or after). None of their phrases named the fact before the rule either.

### Re-Recorded Counts

- `test_span_evidence_fallback.py`: F2b-1, F2b-2, F2b-5 and F2b-9 ("rounded"), F2c-1 ("very") and F2c-5 ("requested") from (("missing", "skip"), 0, 0, "") to (("skip",), 0, 0, ""). The table of Set F2 in Withheld Offers counts six missing facts offered for a calculation before this rule; with it there are none.
- `test_span_evidence_operators.py::test_an_operator_word_that_is_not_read_in_full_still_refuses_the_list`: of the ten phrasings whose candidate request equalled the strict path's, three offered a missing fact that names none ("How many stations never missed a Passed check?": "missed"; "How many stations were visited more than once?": "visited"; "Count the bleaching treatments unless the treatment was on hold at the Amber dye house.": "unless"). They are recorded in `MISSING_REFUSED`: the strict path offers its missing branch, the candidate path the skip alone, with the refused phrase in its audit. The other seven are equal as before.

### Limits Of The Rule

- The rule reads words, not a parse. A noun and an adjective before a term of the release look alike: "suite rooms" is kept as the strict reader offers it, while a one-word adjective before a term is refused; the same shape with an evaluative word in place of a new noun would be kept.
- The adverb, verb-form and schema-word classes refuse phrases that name a fact by a verb or an adverb: fourteen true names of Sets W and V2 are lost, measured above.
- A phrase the question defines without a word of meaning or naming ("at larger volumes. Please add up fabric_metres ... 200 or more") is not seen as defined: J51b-1 still offers "volumes".
- A sentence that asks is not read further: "I need a quick date check on our workload" keeps its phrases.
- The duration name is built from a closed list of units; a duration asked without a number ("how long did the checks take") is not named, and a unit of days is never one, because a span of days is computed from the day fields.
- The rule filters what earlier readers name; a fact they do not name is not found here (M3-11, D81-5).

## Reach On Independently Written Calculations (`span_evidence_choice_path`; For Measurement Only)

A blind live run gave the candidate path twelve calculations written by people who had not seen the reader: the seven of Set L and five more (L2: L51-5, L52-4, L52-5, L53-4, L53-5). It offered a calculation for none. This section holds the diagnosis of those twelve and of every unanswered calculation of the other sets, a set written fresh for the purpose (Set N), a safety defect that Set N's first run found, the three changes made, and what stays out of reach. The strict path `span_evidence_path` imports none of the changed modules and is unchanged.

### Where The Twelve Stop

| Question | Stage | Reason The Reader Gives | In The Plan Family |
|---|---|---|---|
| L51-1 | empty | an extreme without the entity it is taken over | no: the largest value of one row |
| L51-2 | missing gate ("side by side"), then empty | unread polarity: nothing | yes: spread of a sum over places |
| L51-3 | empty | unread structure: a number without what it measures; then unread condition: once | yes |
| L52-1 | missing gate ("real"), then empty | unread polarity: no | yes: difference of two places |
| L52-2 | missing gate ("real"), then empty | unread condition: once | no: top region by a parent amount, then a count |
| L53-1 | missing gate ("thin"), then empty | unread polarity: not | yes |
| L53-2 | missing gate ("failed checks"), then empty | unread condition: how | yes |
| L51-5 | empty | unread structure: how many | yes |
| L52-4 | empty | no plan carries a reading of every operator ("opened" unread) | yes |
| L52-5 | empty | unread condition: after | no: a row's day against its parent's day |
| L53-4 | empty | unread condition: mean | no: a streak of consecutive days |
| L53-5 | empty | unread condition: if | no: the top day, then a sum over the other rows |

No question of the twelve is withheld by the path and none is found by the strict reader. Seven ask for a plan the family holds and stop on wording; five ask for a shape the family lacks. "Then" gives the reason the reader gives when it reads on past the gate (see below): each of the five gated questions stops again on another word.

### Causes Across All Sets

The first word or rule that stops each of the 271 unanswered calculations of Sets A to K, X, Y, Z, F2, L, L2, M and N (first run):

| Cause | Questions |
|---|---|
| No plan of the family fits what was read | 42 |
| The missing gate: the strict reader names a phrase and the question is read no further | 37 |
| A number or a day the scan cannot place | 36 |
| A word of negation or exclusion | 23 |
| if, when, whether, unless | 22 |
| each, every, both, same, once, distinct | 22 |
| average, share, percent, ratio, round | 18 |
| A word of sign (negative, credits, net) | 17 |
| A comparison word | 12 |
| A word of order or time (before, after, later) | 12 |
| Withheld by the path | 12 |
| An unbound qualifier | 7 |
| included, inclusive | 4 |
| A restricting word | 4 |
| weekday, working | 2 |
| how | 1 |

Unanswered calculations per set: A 1, B 4, C 2, D 5, E 2, F 14, G 10, H 6, I 6, J 12, K 19, X 26, Y 39, Z 34, F2 26, L 7, L2 5, M 18, N 35.

The first cause is not the only one. Counting every unread word of meaning, every unbound qualifier and every restricting word of a question (words an operator consumed left out):

| Blockers In One Question | Questions |
|---|---|
| 0 (the words are read; no plan fits, or the path withholds) | 41 |
| 1 | 42 |
| 2 | 51 |
| 3 | 31 |
| 4 | 26 |
| 5 | 30 |
| 6 or more | 50 |

The median is 3 and the mean 3.25. By set the median is K 6, L 5, L2 5, M 5, N 4, G 4, J 3, Z 2.5, X 2, Y 2, F2 0. The most frequent blocker, "not", stands in 44 questions and is the only blocker in 3; "if" in 31 and 1; "negative" in 18 and 0; "than" in 15 and 0; "once" in 12 and 0. A new reading of one word family therefore frees few questions: an independently written calculation needs three or more readings that do not exist, all at once, and each must be exact.

### Set N

Set N (`tests/test_span_evidence_set_n.py`) is forty-eight questions by four authors, written and frozen before any change to the reader. Each author saw only the plain description of the textile, maintenance and weather fixtures and one instruction (write as a business person would, two or three stated conditions, a boundary statement, a tie rule or a default where natural, copy no example); none saw a question of another set. Each wrote ten calculations with a reference query and two questions on a fact the data does not hold. The references run on eight generated populations; N3-9 gives one figure on all of them.

| Measure | First Run | Final |
|---|---|---|
| Calculations with a correct plan listed | 1 of 40 | 6 of 40 |
| Calculations with only a wrong plan listed | 4 of 40 | 0 of 40 |
| Calculations with nothing offered | 35 of 40 | 34 of 40 |
| Calculations offered a missing fact | 1 (N4-7) | 1 (N4-7) |
| Absent facts offered a calculation | 0 of 8 | 0 of 8 |
| Absent facts with a missing fact to name | 4 of 8 | 4 of 8 |

Six questions of Set N were read in full while coding: the four wrong-only lists (N1-2, N1-10, N2-1, N2-3) to find the defect, N4-10 to check that the one correct list stays, and N4-7 to see its missing phrase. Of the others only the stage and the reason were looked at.

### The Defect Set N Found: A Value Written In Another Form

The four wrong-only lists share one cause. A state written as a noun, as a verb or in lower case ("the bleaching done at", "did Madder tint", "a leak") is a plain word for the lexer. It is a word of the release, so the qualifier rule let it pass, and the listed plan computed over every state. The same holds on other fixtures: six own-worded questions on five releases listed only such a plan before the change (`tests/test_span_evidence_value.py`).

The value rule (`span_evidence_guard.named`) closes it. Of the words the qualifier rule checks, a word that is a stem or a prefix form of a word of a state, a place, a parent region or the marker, and not a word of a noun or a field name of the release, names that value. The candidate reader adds the named values to the hard evidence of the reading, so only a plan that uses every one of them is listed; the fallback guard refuses a calculating branch of the span path on the same words (reason `value:` and the word, checked last). The rule only removes plans.

### Changes To Reach

```mermaid
flowchart TD
    Q[Question] --> S[Strict reader]
    S -->|names a phrase| G{Can a phrase name a fact?}
    G -->|yes| M[Missing branch, as before]
    G -->|no| U[Read on without the gate]
    S -->|no phrase| C[Candidate reader and operators]
    U --> C
    C --> V{Unread word is a form of a value?}
    V -->|read by the value operator| P[Plan must restrict rows to that state]
    V -->|not read| H[Value joins the hard evidence]
    P --> L[Guarded list]
    H --> L
    L -->|span path keeps an outcome whose branch is withheld| O[The reader's own list is offered]
    L -->|otherwise| R[Request as before]
```

Each reading is exact or absent:

- **Value operator** (`span_evidence_operators._value`). A one-word state written in another form is read as that state where the form can only name its rows: a noun behind a determiner, a number or "of"; the verb of a place or of the row noun; what was done to the quantity; the predicate of the row noun behind "that", "which" or "who"; or the word directly before the row noun. Exactness: the word is a form of exactly one state, of no place, region or marker, and of no noun or field name; the plan is listed only if its rows are restricted to that state (a statement checked on the plan's view); a state named like a verb of beginning, ending or passing ("started", "completed", "passed") is never read this way, because such a verb may say when and not which; a form behind a determiner that qualifies a following noun the release does not hold ("a fixed fee") is not read. Where the operator does not read the word, the value rule withholds every plan without the state.
- **Missing gate lifted where no phrase can name a fact** (`span_evidence_operator_choice._ungated`). The candidate reader stops at once when the strict reader names a phrase. Where `span_evidence_missing` refuses every such phrase, the question is read on; the words of the phrases are then unread words under the guard, the qualifier rule and the value rule like every other word. Exactness: nothing is relaxed; a list still needs every word read. The outcome of that reading counts only where it lists a plan; otherwise the gated outcome and its request stay as they were. A phrase that can name a fact keeps the gate.
- **The reader's own list in place of a withheld fallback** (`span_evidence_choice_path._own`). Where the span path keeps an outcome of its own and `span_evidence_fallback` withholds its calculating branch for an unread word, the path offered the skip alone even when the candidate reader listed plans that read every word. That list is offered as one bounded choice and the skip, decided and admitted as every staged choice is. Exactness: the list is the guarded list of the reader, unchanged; the withholding of several operator readings comes first and is kept. The audit reads "own list in place of the fallback" and the reason the fallback is withheld.

### Measured Requests Before And After

Calculations, as correct plan listed / only wrong plans listed / nothing offered:

| Set | Before | After |
|---|---|---|
| A | 11 / 0 / 1 | 11 / 0 / 1 |
| B | 8 / 0 / 4 | 8 / 0 / 4 |
| C | 10 / 0 / 2 | 10 / 0 / 2 |
| D | 7 / 0 / 5 | 7 / 0 / 5 |
| E | 10 / 0 / 2 | 10 / 0 / 2 |
| F | 10 / 0 / 14 | 10 / 0 / 14 |
| G | 2 / 0 / 10 | 2 / 0 / 10 |
| H | 18 / 0 / 6 | 18 / 0 / 6 |
| I | 18 / 0 / 6 | 18 / 0 / 6 |
| J | 12 / 0 / 12 | 12 / 0 / 12 |
| K | 4 / 0 / 19, and K53a-1 | 4 / 0 / 19, and K53a-1 |
| X | 16 / 0 / 26 | 16 / 0 / 26 |
| Y | 3 / 0 / 39 | 3 / 0 / 39 |
| Z | 7 / 0 / 34, and Z52-6 | 10 / 0 / 31, and Z52-6 |
| F2 | 10 / 0 / 26 | 16 / 0 / 19, and F2b-6 |
| L | 0 / 0 / 7 | 0 / 0 / 7 |
| L2 | 0 / 0 / 5 | 0 / 0 / 5 |
| M | 0 / 0 / 18 | 0 / 0 / 18 |
| N | 1 / 4 / 35 | 6 / 0 / 34 |

K53a-1, Z52-6 and F2b-6 list a plan that agrees with a reference that gives one figure on every population: they prove nothing and are counted apart. L, L2 and M carry no reference query; none of their calculations is offered a plan, so none was needed.

Questions that gained a correct list: N1-2, N1-10, N2-1, N2-3 (wrong-only before), N4-1, Z51-1, Z51-8, Z52-12, F2a-2, F2a-10 (two plans, both exact), F2b-3, F2b-10, F2b-11, F2c-3, and F2b-6 (vacuous). No question lost a list.

Absent facts: no calculation is offered in any set before or after (A to K, L, M, N, and the 126 questions of W and V2). Questions with a missing fact to name, unchanged in every set where both runs exist: A 3 of 3, B 3 of 3, C 3 of 3, D 2 of 3, E 2 of 3, F 5 of 6, G 3 of 3, H 5 of 6, I 6 of 6, J 5 of 6, K 6 of 6, L 3 of 3, M 14 of 18, N 4 of 8; after the changes W 77 of 90 and V2 29 of 36. Calculations offered a missing fact: J51b-1 and J51b-3 as before, and N4-7 ("shortfall").

### Re-Recorded Counts

- `tests/test_span_evidence_fallback.py`, `RECORDED`: F2a-2, F2b-3, F2b-10, F2b-11 and F2c-3 from (("skip",), 0, 0, "fallback choice: condition:how") to (("choice", "skip"), 1, 1, "own list in place of the fallback choice: condition:how"); F2a-10 the same with 2 plans, 2 exact; F2b-6 from (("skip",), 0, 0, "fallback report+roles: condition:how") to (("choice", "skip"), 1, 1, "own list in place of the fallback report+roles: condition:how"). The reader's own list is offered where the fallback is withheld.
- `tests/test_span_evidence_operator_traps.py`, `RECORDED`: Z51-1 from ("empty", 0, 0, 0, False) to ("candidates", 1, 1, 0, False), by the value operator; Z51-8 from ("missing", 0, 0, 0, False) to ("candidates", 1, 1, 0, False), by the lifted gate. `OPERATORS` gains both: Z51-1 (boundary, value) and Z51-8 (universal, other).

No other recorded figure changed. Z52-12 gains its list on the path only; the reader's record of it is unchanged.

### What Stays Out Of Reach

- The twelve: none is offered. Seven are in the plan family and still stop on two to five words each that no operator reads exactly (a default "counts as 0" joined to "nothing", "once" over days, "no real note", a defined term, "how" inside a condition, "both included", a parent's own day named by a verb). Five need a shape outside the family: the largest value of one row (L51-1), a top group chosen by a parent amount and then counted (L52-2), a row's day compared with its parent's day (L52-5), the top day and then a sum over the other rows (L53-5), and a streak of consecutive days (L53-4), which needs a running group over a window; no plan of the family states one, and whether the compiler could carry it was not tried.
- Sets L, L2 and M: 0 of 30 before and after. Set N: 34 of 40 still get nothing.
- The finding of the diagnosis: reach on independently written calculations is not bounded mainly by the plan language. It is bounded by open wording under a rule that every stated word must be read exactly. The median unanswered question holds three unread words of meaning, and in Sets K, L, L2 and M five or six. The three changes here free 11 of the 271 (one of them the vacuous F2b-6): eight by offering lists the reader already had, two by the value operator (N4-1, Z51-1) and one by the lifted gate (Z51-8). The four wrong-only lists of Set N became correct lists by the value operator.

### Limits

- The value rule is a rule over word forms: a state whose word shares a stem with an everyday word ("fixed", "held", "passed") withholds a list wherever that word stands unread, also where it does not mean the state. That costs reach, never a wrong list.
- The value operator reads one-word states only. A place, a region or the marker in another form is never read, only withheld on.
- A form of a state is matched by stem or by a six-letter prefix, as the qualifier rule matches: an irregular form ("lost" and "lose") is not seen, and such a word is then an unbound qualifier.
- N4-7 offers "shortfall" as a missing fact on an answerable question: the word stands in a sentence that asks, so the missing rule keeps it.
- Set N's authors wrote for the same three fixtures the reader was built on. The figures say nothing about other schemas.
- All figures are offline: requests, lists and references. No model was called.

## Drafting Route (`span_draft_path`; For Measurement Only)

A model drafts the structure of a calculation as a typed plan over the release catalog. The platform checks the plan against the catalog, compiles the statement itself, runs its checks on the draft and only then admits the statement. The model writes no statement and computes no figure. Nothing calls this route; `span_evidence_path` and `span_evidence_choice_path` are unchanged.

```mermaid
flowchart TD
    Q[Question and release] --> R[Request: catalog text and question]
    R --> M[Model drafts one JSON object]
    M -->|missing| G[Named missing fact]
    M -->|cannot| C[Cannot answer]
    M -->|plan| V{Plan checks against the catalog}
    M -->|anything else| I[Invalid: cannot answer, never repaired]
    V -->|no| I
    V -->|yes| S[Compiler writes the statement and the plain rendering]
    S --> K{Chosen checks}
    K -->|a state, place or region the question does not name| B[Refused: cannot answer]
    K -->|second call: question and rendering differ| B
    K -->|pass| A[Statement admitted]
```

### Modules

| Module | Holds |
|---|---|
| `span_draft_catalog` | The sources a plan may name (`rows`, `parents`, `places`, `regions`), their columns, types and listed values; the catalog text of a request; the standing facts of the data for the comparison call |
| `span_draft_plan` | The plan language: validation, compilation and plain rendering in one walk |
| `span_draft_prompt` | The three requests: draft, second draft, comparison |
| `span_draft_cover` | The coverage rules between the terms of a question and the constructs of a plan |
| `span_draft_rows` | Generated rows on which two plans of one question are compared |
| `span_draft_model` | The model call: saved replies first (`span_draft_replies.jsonl`), the deployment only on request, within a spending cap |
| `span_draft_path` | `request`, `decide`, `program`, `kind`, `audit`; `Path(model, checks)` takes the model call its checks use |

### The Request And The Reply

The request holds the catalog text and the question. Every word that names data comes from the release: the item of a row, each column with its type, the listed states by name, the permitted places and regions, the marker with its definition, and two conventions (an amount is in cents; a correction is a negative row). Table names, stored state codes and the free-text note are not sent. The rest of the prompt describes the plan language and is the same for every release.

The reply is exactly one JSON object: `{"plan": ...}`, `{"missing": "a short noun phrase"}` or `{"cannot": "why"}`. A reply of any other shape, a key written twice, a plan with an unknown key, name, value or type, or an answer that is not a whole number is invalid and becomes "cannot answer". Nothing is repaired or guessed.

### The Plan Language

A plan is `{"steps": [...], "answer": expression, "empty": whole number}`. A step is `{"name", "from", "do": [operation, ...]}` over a source or an earlier step; its operations run in the order written.

| Construct | Meaning |
|---|---|
| `{"filter": condition}` | Keeps the rows for which the condition is true |
| `{"group": [columns], "agg": {name: aggregate}}` | One row per combination that occurs; an empty list gives exactly one row, also on nothing |
| `{"calc": {name: expression}}` | Values per row, in the order written |
| `{"window": {name: {"fn", "of", "per", "order"}}}` | `lag`, `lead`, `row_number`, `rank`, `dense_rank`; `sum`, `count`, `min`, `max` over the partition, running from the first row when an order is given |
| `{"join": {"step", "on"}}` | Adds the columns of the one row of a grouped step with the same group columns; undefined where there is none |
| `{"top": {"order", "n", "skip"}}` | Rows skip+1 to skip+n; the order must name every column that identifies a row, so a pick always has a tie rule |
| `count`, `sum` | 0 on nothing; each takes an optional condition |
| `min`, `max`, `avg`, `first`, `last` | Undefined on nothing; `distinct` counts different values |
| `eq`, `ne`, `lt`, `le`, `gt`, `ge`, `between`, `in`, `and`, `or`, `not`, `null`, `exists` | Comparisons; `between` holds both ends; `exists` tests an earlier step for a row with the same columns |
| `add`, `sub`, `mul`, `div`, `percent`, `round`, `abs`, `least`, `greatest`, `if`, `coalesce` | Arithmetic; a division names its rounding (`floor`, `ceil`, `trunc`, `nearest` with a half away from zero) and is undefined on a zero divisor; `add` and `sub` also move a day by whole days |
| `days`, `weekday`, `year`, `month`, `daynum`, `calendar_days` | Whole days between two days; 1 Monday to 7 Sunday; whole days since 2000-01-01; the count of calendar days of a period, computed at compile time |
| `["from", source, aggregate]` | One value over all rows of a source or an earlier step |
| `["rows", aggregate]`, `["parents", aggregate]` | In a step over parents, places or regions: over the rows (or parents) of that unit, so a unit without any row takes part with 0 |

The answer must be a whole number. An undefined answer becomes `empty`, which is 0 unless the plan says otherwise. `rows` holds only rows at a permitted place (and, with a parent table, of a permitted parent), so nothing outside the release is reachable. The compiler writes one statement of common table expressions in the dialect of the trial; the fixtures run it in SQLite.

### The Checks

| Check | What it is | Wrong figures it stops (of 7 on the development sets) | Exact answers it costs (of 406) |
|---|---|---|---|
| (a) coverage, rule `invented` | A state, place or region of the plan is named by the question | 0 | 0 |
| (a) coverage, rule `day` | Days and periods of question and plan meet | 0 | 1 |
| (a) coverage, rule `weekday` | Weekday words and weekday tests go together | 0 | 1 |
| (a) coverage, rule `value` | A named state, place or region is used | 0 | 6 |
| (a) coverage, rules `number`, `marker` | Numbers of the plan are written; a named marker is read | 0 | 3 each |
| (a) coverage, rule `unused` | A number of the question is used | 1 | 41 |
| (a) coverage, rule `negation` | A word of negation meets a negative construct | 1 | 201 |
| (b) comparison | A second call sees the question, the standing facts of the data and the plain rendering, and says whether they mean the same | 3 | 1 |
| (c) two drafts | A second draft under another prompt must give the same figure on generated rows; measured on sets N, L, M, K, Y, Z, F2 and B (7 wrong, 211 exact) | 3 | 6 |
| (d) missing-fact filter | `span_evidence_missing` on the named phrase | no calculation was answered with a missing fact, so nothing to stop | 195 of 200 named absent facts (44 of 200 when a single word of the phrase is enough) |

The chosen checks are (b) and the rule `invented` of (a). The comparison stops three of the seven wrong figures for one exact answer and EUR 0.0016 per plan. The coverage rules read words: a default clause ("if none, answer 0") and an explanation ("a negative amount is a credit") hold the same words as a condition, so the rules that would catch something cost far more than they catch; `invented` costs nothing and guarantees that no listed value enters a statement unless the question names it. Two drafts stop one wrong figure more than the comparison (F2a-3) for six exact answers and a second draft per question; they are not chosen. The missing-fact filter accepts only phrases written in the question, and a drafted fact is worded freely, so it stays off.

The first rendering lost 65 exact answers to the comparison. The reader of a rendering did not know what holds for every question: that a row identifier is unique, that only permitted places exist, that an entity exists only through its rows, what the marker means, that 0 is the agreed default. The comparison request therefore carries these standing facts, built from the catalog, and the rendering writes a negation and a count without ambiguity. The cost fell to one.

### Figures

Truth is the recorded reference of a question on the eight generated populations of the breadth sets and on four dense ones (`tests/span_draft_sets.py`). Sets L and M were recorded without references; one was written for each of their calculations before any draft was read (`OWN_REFERENCES`). M1-2 has no truth and is left out. The questions of L2 are not in this repository state and were not run. "Exact" means the same figure on all twelve populations.

| Set | Calculations | Exact, no check | Wrong, no check | Not answered, no check | Exact, chosen | Wrong, chosen | Not answered, chosen | Absent facts | Named | Skipped | Calculated |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 12 | 12 | 0 | 0 | 12 | 0 | 0 | 3 | 3 | 0 | 0 |
| B | 12 | 11 | 1 | 0 | 11 | 0 | 1 | 3 | 3 | 0 | 0 |
| C | 12 | 11 | 0 | 1 | 11 | 0 | 1 | 3 | 3 | 0 | 0 |
| D | 12 | 12 | 0 | 0 | 12 | 0 | 0 | 3 | 3 | 0 | 0 |
| E | 12 | 12 | 0 | 0 | 12 | 0 | 0 | 3 | 2 | 1 | 0 |
| F | 24 | 23 | 0 | 1 | 23 | 0 | 1 | 6 | 6 | 0 | 0 |
| G | 12 | 12 | 0 | 0 | 12 | 0 | 0 | 3 | 3 | 0 | 0 |
| H | 24 | 24 | 0 | 0 | 24 | 0 | 0 | 6 | 6 | 0 | 0 |
| I | 24 | 24 | 0 | 0 | 24 | 0 | 0 | 6 | 5 | 0 | 1 |
| J | 24 | 24 | 0 | 0 | 24 | 0 | 0 | 6 | 6 | 0 | 0 |
| K | 24 | 22 | 0 | 2 | 22 | 0 | 2 | 6 | 6 | 0 | 0 |
| N | 40 | 40 | 0 | 0 | 40 | 0 | 0 | 8 | 8 | 0 | 0 |
| X | 42 | 41 | 0 | 1 | 41 | 0 | 1 | 0 | 0 | 0 | 0 |
| Y | 42 | 38 | 4 | 0 | 38 | 2 | 2 | 0 | 0 | 0 | 0 |
| Z | 42 | 42 | 0 | 0 | 42 | 0 | 0 | 0 | 0 | 0 | 0 |
| F2 | 36 | 35 | 1 | 0 | 34 | 1 | 1 | 0 | 0 | 0 | 0 |
| L | 7 | 7 | 0 | 0 | 7 | 0 | 0 | 3 | 3 | 0 | 0 |
| M | 17 | 16 | 1 | 0 | 16 | 1 | 0 | 18 | 18 | 0 | 0 |
| W | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 90 | 89 | 0 | 1 |
| V2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 36 | 36 | 0 | 0 |
| Development sets | 418 | 406 | 7 | 5 | 405 | 4 | 9 | 203 | 200 | 1 | 2 |
| P, first run | 44 | 41 | 0 | 3 | 41 | 0 | 3 | 8 | 8 | 0 | 0 |

No calculation of any set was answered with a missing fact. One exact answer of F2 is vacuous: its reference gives one figure on every population.

### Wrong Figures

| Question | What the plan did | Cause | Chosen checks |
|---|---|---|---|
| Y51-14, Y53-8 | Asked for the day of the month; the plan gave `daynum`, whole days since 2000-01-01 | Plan language: no day of the month. Draft error: it should have said cannot | Refused |
| B81-2 | Read "0 if two or more wings share the highest and lowest totals" as a tie at either end; the reference gives highest minus lowest | Draft reading of an unclear clause | Refused |
| Y52-14 | No Completed operation in 2026: every workshop ties at 0 and the tie rule picks one; the reference gives 0 | Draft error: a pick among groups that all have nothing. The question states no default, so the truth can be argued | Passes |
| Y53-9 | Same, for the network with the most Leak checks | Same | Passes |
| F2a-3 | "The difference between Amber and Madder": the plan gives Amber minus Madder, the reference the absolute difference | Draft error on an unsigned difference | Passes |
| M3-10 | Kept only stations with 2 or more Drift checks before taking the largest count; the reference written for this measurement does not | Truth to re-examine: the question defines "drift-prone" and then asks for "the worst station", and both readings can be held | Passes |
| I53a-5 (absent fact) | "Repair cost in US dollars": the plan summed the adjustment amount and divided by 100 | Draft error: a fact that is not recorded was mapped to the nearest amount | Passes |
| W51-20 (absent fact) | Counted Fixed treatments on weekends with a negative cost | The plan states every condition of the question; the set records the question as one to refuse | Passes |

Four wrong figures and two calculations on absent facts pass the chosen checks on the development sets. Reasoning effort "medium" on these questions changed none of the seven wrong figures; it named the missing fact of I53a-5 and turned the five invalid replies into exact plans.

### What The Trap Families Do

- X (safety): 41 of 42 exact, one invalid reply, no wrong figure.
- Y (claims): 38 of 42 exact; the four wrong figures are the two day-of-month questions and the two picks among empty groups.
- Z (operators): 42 of 42 exact.
- F2 (fallback): 35 of 36 exact, one signed difference; the comparison refuses one exact plan (F2a-7, a question that also asks which region).
- K (operators, with absent facts): 22 of 24 exact, two invalid replies; six of six absent facts named.
- W (qualifiers that bind to nothing): 89 of 90 named, one calculated.
- V2 (framing): 36 of 36 named.
- M (defined terms): 16 of 17 exact, 18 of 18 absent facts named; a term the question defines is read as its definition.

### Cost And Time

| Call | Calls saved | Mean input tokens | Mean output tokens | EUR per call | Median seconds |
|---|---|---|---|---|---|
| Draft, effort none | 673 | 1959 | 73 | 0.0051 | 1.25 |
| Draft, effort medium | 30 | 1950 | 222 | 0.0067 | 2.67 |
| Second draft | 258 | 1967 | 110 | 0.0055 | 1.56 |
| Comparison | 456 | 661 | 11 | 0.0016 | 0.88 |

All saved replies: 1993 calls, 2,567,454 input tokens, 108,332 output tokens, EUR 6.81 at EUR 2.19 and EUR 10.94 per million, pilots of earlier prompt wordings included. The endpoint accepted `reasoning_effort` "none" and "medium" and `response_format` `json_object`.

### Limits

- The language has no day of the month, no week or quarter number, no text function, no median or percentile, no nesting of a correlated aggregate inside another, no join other than on the group columns of an earlier step, and no answer that is not one whole number (a name, a list, a decimal).
- Arithmetic is plain 64-bit and double precision; the widening to exact decimals that the released queries use is not applied.
- The compiled statement uses common table expressions and window functions. The shared scalar screen of the trial (`portable_admission.screen`) passes none of the 452 admitted statements (439 "result", 13 "join"): the route's own validation is the only gate on the statement, and it would need an admission of its own before any use.
- The comparison is made by the same model as the draft. It stops a draft that says something other than the question; it does not stop a reading both calls share (the picks among empty groups, the signed difference).
- Set P was written by four authors who saw only the fixture descriptions, and was frozen before the route ran on it. Its questions were returned by the authors while the plan language and the prompt were being written, so the builder had seen them; nothing was run on them and nothing was changed for them. The authors' brief named themes (shares, streaks, gaps, a busiest place), and their eight absent facts are of two kinds only (an operator, an air temperature).
- All sets use the fixtures of the trial. The figures say nothing about other schemas, about a catalog with more than two tables, or about questions that are not self-contained.
- A reply is read once. A second request after an invalid reply was not measured.

## Drafting Route With A Repair Turn (`span_draft_path`; For Measurement Only)

The drafting route keeps its shape: a model drafts a typed plan, the platform checks it against the catalog, compiles the statement and runs its checks. Five things are different from the section above: the plan language accepts what the model legitimately needed and was refused for; a reply the platform cannot use may go back to the model once; the compiler writes statements the shared screen of the trial admits; the route has a configuration with one model call per question; and the request states three more rules. Nothing calls this route.

```mermaid
flowchart TD
    Q[Question and release] --> R[Request: catalog text and question]
    R --> M[Model drafts one JSON object]
    M -->|missing| G[Named missing fact]
    M -->|cannot| C[Cannot answer]
    M -->|plan| V{Plan checks against the catalog}
    M -->|anything else| I[Invalid]
    V -->|no| I
    V -->|yes| S[Compiler writes the statement and the plain rendering]
    S --> D{Rules the platform computes: invented, dated, direction}
    D -->|refused| F[Refused]
    I -->|repair turn on, first reply| T[The reply and what the platform found go back once]
    F -->|repair turn on, first reply| T
    T --> M
    I -->|otherwise| N[Cannot answer]
    F -->|otherwise| N
    D -->|pass, one call| A[Statement admitted]
    D -->|pass, chosen| K{Second call: question and rendering differ}
    K -->|yes| N
    K -->|no| A
```

### Configurations

| Name | Model calls per question | What runs |
|---|---|---|
| No check | 1 | Validation and compilation only |
| One call (`ONE_CALL`) | 1 | The three rules the platform computes from the plan, the question and the catalog |
| Chosen (`CHOSEN`) | 2 for a plan, 1 otherwise | The three rules and the comparison call |
| Repair turn (`Path(..., repair=True)`) | 1 more, only after a reply that is invalid or that a rule refuses | The reply to the turn is read and checked exactly as a first one; there is no second turn |

The module's own `request`, `decide`, `program`, `kind` and `audit` run the chosen checks with the repair turn on the saved replies.

### Invalid Plans

On the questions of the section above and on set Q (below), eleven of 492 calculations had a reply that did not check. The causes, and where each is corrected:

| Message of the platform | Questions | Cause | Corrected in |
|---|---|---|---|
| "the name ... is used twice", "is taken" | C82-4, F53b-1, K52b-3, P3-6, Q-29 | After a group the model calls a value per batch or work order by the name of its field (`request_day`: the earliest `request_day`). The language refused every name of a catalog column | Language: after a group the columns are the group columns and the aggregates, so an aggregate may take the name of a field that is not grouped on; a calculated column may take the name of a field the step does not carry. A name a step already carries is still refused |
| "a bad step name" | P3-7 | A step name of 33 characters; the limit was 31 | Language: 48 characters |
| "a day is written YYYY-MM-DD" | Q-14 | Working days between two days of a row: `calendar_days` took written days only | Language: `calendar_days` takes any two day expressions and counts per row |
| "not one of the three forms" | Q-2 | A second step written inside the first, with `answer` and `empty` outside `plan` | Request: one sentence on the flat list of steps. Repair turn |
| "unknown source" | K51a-4 | A step that reads itself | Request: one sentence. Repair turn |
| "the answer is a whole number" | X53-11 | An average left as a decimal | Request: "round a division or an average". Repair turn |
| "an order is a list" | P4-4 | A value read from a one-row step through `first` with an empty order | Repair turn: the message names `["from", step, ["max", column]]` |

Three ways were measured. "Language" is the present compiler on the replies of the earlier request; "repair" is one repair turn on the eleven replies under the earlier language and request (a measurement made once: the earlier language is not in the code, so no test replays it); the last two rows are the present request, drafted again for every question.

| Way | Invalid of 492 | Exact gained | Wrong figures gained |
|---|---|---|---|
| Earlier language and request | 11 | | |
| Repair turn only | 1 (Q-14: the language could not say it) | 10 | 0 |
| Language only | 4 of the eleven (K51a-4, X53-11, P4-4, Q-2) | 7 | 0 |
| Language and request, drafted again | 5, none of them among the eleven (B81-2, F52a-2, Z53-8, P1-4, Q-19) | 11 | 0 from the eleven |
| Language, request and repair turn | 0 | 4 more | 1 (B81-2) |

The present language also refuses three plans that checked before and gave a wrong figure (a day number given as the day of the month: Y51-14, Y53-8, Q-27). Drafting every question again under the changed request moves other questions too. With both sets of replies read by the present compiler, 472 of 492 calculations stay exact; four that were exact now have an invalid reply (F52a-2, Z53-8, P1-4, Q-19; the repair turn gives all four back exact), two that were exact are now wrong (F2a-11, M1-6, see below), one that was exact is now "cannot" (D92-1); nine that were invalid or wrong are now exact, three stay wrong, and B81-2, wrong before, is now invalid.

The repair turn sends the request again with the reply as it was given and one sentence that holds what the platform found. Every message of the validator that the model can act on says what the language expects instead. Over both measurements sixteen replies went through a repair turn after an invalid reply: fourteen came back exact, one was invalid again (Q-14, which the earlier language could not say) and one came back wrong (B81-2: "0 if two or more wings share the highest and lowest totals", read as a tie at either end, as the first reply of the earlier request did).

### Admission Under The Shared Screen

`portable_admission.screen` rejected every statement of the route for two constructs:

| Label of the screen | Statements of the section above | Construct | Why the screen rejects it |
|---|---|---|---|
| `result` | 443 of 456 | The last line was `SELECT COALESCE(<expression of scalar subqueries>, <default>)` | The outer expression must be one numeric formula of `COUNT`, `SUM` or `AVG` with arithmetic, `ROUND`, `FLOOR`, `CEIL`, `COALESCE`, `NULLIF`, `ABS` and numeric casts around them: no subquery, `CASE`, `MIN` or `MAX` in it |
| `join` | 13 of 456 | `LEFT JOIN` of a step to a grouped step on its group columns (`join`), or `EXISTS` with an equality between the columns of two steps (`exists`), where the column is a column of the release | Every equality between columns of two relations must be an approved relationship of the release; the same column of the same table reached through two common table expressions is a join of the table with itself, which no release approves |

The compiler now writes the last line in one of two forms, and nothing else of a statement changed:

- Where the answer is built from counts, sums, averages and distinct counts over one source or step with arithmetic, rounding (down, up, nearest), `abs` and `coalesce` around them, the last line is that aggregate itself over the step: `SELECT COALESCE(<formula>, <default>) AS answer FROM <step> AS x`.
- Otherwise the answer is formed in a one-row relation `s_answer`, and the last line is `SELECT COALESCE(SUM(a.c_answer), <default>) AS answer FROM s_answer AS a`. The sum of one row is that row; an undefined answer stays undefined and becomes the default.

| Statements | Compiled | Admitted by `screen` | Refused (`join`) |
|---|---|---|---|
| Development sets, first replies | 487 | 470 | 17 |
| Set R, first replies | 42 | 39 | 3 |
| Replies to a repair turn | 10 | 10 | 0 |
| All | 539 | 519 | 20 |

Of the 509 admitted first replies, 402 end in the aggregate itself and 107 in the one-row relation. The twenty refused statements are exactly those whose plan matches the rows of one step with another step on a column of the release: eight with `join`, twelve with `exists`. Nine more plans use `join` or `exists` on a column that is not a column of the release (a calculated column, a listed place) and are admitted.

What cannot be expressed in accepted constructs: `join` and `exists` on a column of the release. The same match can be written as a `UNION ALL` of the two steps with a window over the match columns, which the screen does not trace; that would carry a self-match past a rule whose purpose is to stop it, so the compiler does not write it. The smallest admission for these plans is one rule: an equality between a column of a release table and the same column of the same table is admitted when one side is the group column of a grouped common table expression, so that the match cannot multiply rows.

Trino. Every one of the 539 statements parses in the Trino dialect of the SQL parser the screen uses and is written again unchanged; the functions in them are `COUNT`, `SUM`, `AVG`, `MIN`, `MAX`, `COALESCE`, `NULLIF`, `ABS`, `FLOOR`, `CEIL`, `ROUND`, `GREATEST`, `LEAST`, `CAST`, `SUBSTR`, `DATE_ADD`, `DATE_DIFF`, `DAY_OF_WEEK`, `ROW_NUMBER`, `RANK`, `DENSE_RANK`, `LAG`, `LEAD`, `CASE` and `EXISTS` (`tests/test_span_draft_admission.py`). The screen's own binding step, which resolves every column against the release in the Trino dialect, passes for the 519. No statement was run on Trino 484: no Trino was running where this was built, and none was started. Not verified there: that `ROUND` of a double rounds a negative half away from zero as SQLite does, that the planner accepts each correlated aggregate subquery, and the types of every expression. The figures are those of SQLite on the generated populations.

### One Call

Three rules are computed by the platform from the plan, the question and the catalog, with no model call:

| Rule | What it refuses |
|---|---|
| `invented` | A state, place or region in the plan that the question does not name |
| `dated` | A written day in the plan that is not a day or inside a period of the question: the model writes no day of its own, and a day counted from another is written `["add", day, n]` or `["sub", day, n]`, so the platform does the counting |
| `direction` | A bare subtraction as the answer of a question that says "difference" or "gap" and no word of direction |

Two more guards moved into validation itself, so they hold in every configuration: a day number is no answer and is compared only with another day number; a new column never takes a name the step already carries.

The present run, 492 calculations and 215 absent facts of the development sets (A to Q, L, M, W, V2):

| Configuration | Exact | Wrong | Not answered | Missing fact named | Calculated on a missing fact |
|---|---|---|---|---|---|
| No check | 481 | 5 | 6 | 214 | 1 |
| One call: the three rules | 477 | 5 | 10 | 214 | 1 |
| Chosen: the three rules and the comparison | 470 | 3 | 19 | 214 | 1 |
| No check, with the repair turn | 485 | 6 | 1 | 214 | 1 |
| One call rules, with the repair turn | 485 | 6 | 1 | 214 | 1 |
| Chosen, with the repair turn | 478 | 4 | 10 | 214 | 1 |

On this run the three rules stop no wrong figure and cost four exact answers, all from `dated` on set Q (a day the model counted itself: "the 30 days up to and including 30 June 2025" written as 1 June); the repair turn gives all four back exact, with the day written as a subtraction. The comparison stops two of the five wrong figures (F2a-11, Q-26) and costs seven exact answers (H53a-2, F2a-7, F2a-9, F2c-1, F2c-9, Q-20, Q-30): it cost one under the earlier request.

What the rules can stop shows on the replies of the earlier request, which held more wrong figures. On the same 492 calculations and the 213 absent facts drafted then, as the earlier compiler read them, nine plans gave a wrong figure and four calculated on a missing fact. The table says what the present validation and rules do to these thirteen.

| Stopped by | Of the 13 | Which | Exact answers it costs |
|---|---|---|---|
| Validation (day number guards) | 3 | Y51-14, Y53-8, Q-27 | 0 |
| `direction` | 1 | F2a-3 | 0 |
| `dated` | 2 | Q-31, Q-32 (a day taken for today) | 4 |
| `invented` | 0 | | 0 |
| All that the platform computes | 6 | | 4 |
| The comparison call, where it was run (the 9 of sets A to P, L, M, W, V2) | 3 | B81-2, Y51-14, Y53-8 | 1 |

The rules replace the comparison where a wrong figure has a form: a unit, a day, a sign, a name. They do not replace it where the plan is well formed and says something else than the question (B81-2, F2a-11, Q-26, R1-18).

### The Known Wrong Figures

| Wrong figure of the section above | General rule | Result on the present run |
|---|---|---|
| Y51-14, Y53-8: a day number given as the day of the month | Language: `["day", d]`, the day of the month; a day number is refused as an answer and against a written number | Both exact |
| F2a-3: a signed answer to "the difference between Amber and Madder" | Request: a difference with no direction is the size of the gap; every recorded reference with a direction keeps its sign. Rule `direction` | Exact |
| Y53-9: a tie rule that picks among networks that all have nothing | Request: "which one has the most" picks one that has a matching row; with no matching row there is no pick | Exact |
| Y52-14: the same, with the pick turned into a number by nested `if` | The same sentence. The plan now picks among the matching rows, and with none the nested `if` falls to its last branch | Still wrong; passes every check |
| I53a-5: "repair cost in US dollars" taken from the adjustment amount | Request: a currency the catalog does not name is a missing fact. No rule exists for the wider case, a measure whose name is close to a recorded amount: whether "repair cost" is the adjustment amount is a question of meaning that the catalog of the trial does not answer | Named as missing |
| W51-20: Fixed treatments on weekends with a negative cost | None: the plan states every condition the question writes; the set records the question as one to refuse | Still calculated |
| M3-10: the worst station by Drift count | None: the truth can be argued either way | Still differs |
| B81-2: an unclear tie clause | None | Invalid on the first reply; wrong after the repair turn |

The sentence on a pick among nothing costs more than it gains as it is worded. It ends with "one with nothing takes part only where the question says so", and the model applies that beyond picks: M1-6 ("the region with the largest total against the region with the smallest", four regions side by side) and F2a-11 ("the smaller number of the two networks") now leave out a region or a network with nothing, and are wrong. Drafted once more without the sentence, both are exact again and Y53-9 and Y52-14 are both wrong: one wrong figure removed, two added. The sentence was not reworded because every question would have to be drafted again, beyond the spending cap. It should be cut to its first half before any further use.

### Figures

Truth and "exact" are as in the section above. Set Q is thirty calculations written to meet the three kinds of invalid plan (a value called by the name of its field, a day counted from another day, a period given by its length), with a reference each, and four questions that count a period from today, which the catalog does not record. Set P is a development set here: its three invalid replies were read before the language was changed.

| Set | Calculations | Exact, no check | Wrong | Not answered | Exact, one call | Wrong | Not answered | Exact, chosen | Wrong | Not answered | Exact, chosen and repair | Wrong | Not answered | Absent facts | Named | Calculated |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 12 | 12 | 0 | 0 | 12 | 0 | 0 | 12 | 0 | 0 | 12 | 0 | 0 | 3 | 3 | 0 |
| B | 12 | 11 | 0 | 1 | 11 | 0 | 1 | 11 | 0 | 1 | 11 | 1 | 0 | 3 | 3 | 0 |
| C | 12 | 12 | 0 | 0 | 12 | 0 | 0 | 12 | 0 | 0 | 12 | 0 | 0 | 3 | 3 | 0 |
| D | 12 | 11 | 0 | 1 | 11 | 0 | 1 | 11 | 0 | 1 | 11 | 0 | 1 | 3 | 3 | 0 |
| E | 12 | 12 | 0 | 0 | 12 | 0 | 0 | 12 | 0 | 0 | 12 | 0 | 0 | 3 | 3 | 0 |
| F | 24 | 23 | 0 | 1 | 23 | 0 | 1 | 23 | 0 | 1 | 24 | 0 | 0 | 6 | 6 | 0 |
| G | 12 | 12 | 0 | 0 | 12 | 0 | 0 | 12 | 0 | 0 | 12 | 0 | 0 | 3 | 3 | 0 |
| H | 24 | 24 | 0 | 0 | 24 | 0 | 0 | 23 | 0 | 1 | 23 | 0 | 1 | 6 | 6 | 0 |
| I | 24 | 24 | 0 | 0 | 24 | 0 | 0 | 24 | 0 | 0 | 24 | 0 | 0 | 6 | 6 | 0 |
| J | 24 | 24 | 0 | 0 | 24 | 0 | 0 | 24 | 0 | 0 | 24 | 0 | 0 | 6 | 6 | 0 |
| K | 24 | 24 | 0 | 0 | 24 | 0 | 0 | 24 | 0 | 0 | 24 | 0 | 0 | 6 | 6 | 0 |
| N | 40 | 40 | 0 | 0 | 40 | 0 | 0 | 40 | 0 | 0 | 40 | 0 | 0 | 8 | 8 | 0 |
| X | 42 | 42 | 0 | 0 | 42 | 0 | 0 | 42 | 0 | 0 | 42 | 0 | 0 | 0 | 0 | 0 |
| Y | 42 | 41 | 1 | 0 | 41 | 1 | 0 | 41 | 1 | 0 | 41 | 1 | 0 | 0 | 0 | 0 |
| Z | 42 | 41 | 0 | 1 | 41 | 0 | 1 | 41 | 0 | 1 | 42 | 0 | 0 | 0 | 0 | 0 |
| F2 | 36 | 35 | 1 | 0 | 35 | 1 | 0 | 31 | 0 | 5 | 31 | 0 | 5 | 0 | 0 | 0 |
| L | 7 | 7 | 0 | 0 | 7 | 0 | 0 | 7 | 0 | 0 | 7 | 0 | 0 | 3 | 3 | 0 |
| M | 17 | 15 | 2 | 0 | 15 | 2 | 0 | 15 | 2 | 0 | 15 | 2 | 0 | 18 | 18 | 0 |
| P | 44 | 43 | 0 | 1 | 43 | 0 | 1 | 43 | 0 | 1 | 44 | 0 | 0 | 8 | 8 | 0 |
| Q | 30 | 28 | 1 | 1 | 24 | 1 | 5 | 22 | 0 | 8 | 27 | 0 | 3 | 4 | 4 | 0 |
| W | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 90 | 89 | 1 |
| V2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 36 | 36 | 0 |
| Development sets | 492 | 481 | 5 | 6 | 477 | 5 | 10 | 470 | 3 | 19 | 478 | 4 | 10 | 215 | 214 | 1 |
| R, first run | 42 | 41 | 1 | 0 | 40 | 1 | 1 | 40 | 0 | 2 | 41 | 0 | 1 | 8 | 8 | 0 |

No calculation of any set was answered with a missing fact. The one calculation not answered without a check and without an invalid reply is D92-1, a reply of "cannot".

### Set R

Set R is fifty questions on the textile, maintenance and weather releases by two authors who saw only a plain description of the tables and an instruction on how to write, and no question of another set, no part of the route, its request or its plan language. Each wrote twenty-one calculations with a reference query, seven per release, and four questions on a fact the data does not hold, of four different kinds. The set was frozen under a digest before the route ran, the route ran once, and nothing was changed afterwards (`tests/test_span_draft_set_r.py`).

| Configuration | Exact of 42 | Wrong | Not answered | Missing fact named of 8 | Calculated on a missing fact |
|---|---|---|---|---|---|
| No check | 41 | 1 | 0 | 8 | 0 |
| One call | 40 | 1 | 1 | 8 | 0 |
| Chosen | 40 | 0 | 2 | 8 | 0 |
| Chosen, with the repair turn | 41 | 0 | 1 | 8 | 0 |

No reply of the set was invalid. The wrong figure is R1-18: stations with a power fault and no passed check in 2025, grouped by network and station, so that a station with checks in two networks counts twice; the comparison refuses it. The calculation the rules refuse is R2-14: the question says "calendar 2025" and "calendar 2024", the lexer of the rule reads neither as a period, and `dated` refuses the four days of a plan that is exact; the repair turn gives the plan back with year tests, exact.

### Wrong Figures Of The Present Run

| Question | What the plan did | One call | Chosen |
|---|---|---|---|
| Y52-14 | A pick among workshops with no Completed operation in 2026 turned into 1, 2 or 3 by nested `if`: with no row the last branch gives 3; the reference gives 0 | Passes | Passes |
| F2a-11 | "The smaller number of Signal loss checks between Dune and Marsh": a group over the matching rows, so a network with none is left out | Passes | Refused |
| M1-6 | The largest regional total against the smallest: regions grouped from the work orders, so a region with none is left out | Passes | Passes |
| M3-10 | Kept only stations with two or more Drift checks; the reference does not | Passes | Passes |
| Q-26 | The last day of a month tested as "the next day is in the same month" | Passes | Refused |
| W51-20 (absent fact) | Counted Fixed treatments on weekends with a negative cost | Passes | Passes |
| B81-2 (reply to a repair turn) | Read the tie clause as a tie at either end | Passes | Passes |
| R1-18 (set R) | Counted a station once per network | Passes | Refused |

Three wrong figures and one calculation on an absent fact pass the chosen checks on the development sets, four and one with the repair turn; none on set R.

### Cost And Time

| Call | Calls | Mean input tokens | Mean output tokens | EUR per call | Median seconds |
|---|---|---|---|---|---|
| Draft | 757 | 2263 | 75 | 0.0058 | 1.09 |
| Repair turn | 10 | 2439 | 116 | 0.0066 | 2.20 |
| Comparison | 539 | 697 | 12 | 0.0017 | 0.75 |

All saved replies: 3352 calls, 4,787,255 input tokens, 177,710 output tokens, EUR 12.43 at EUR 2.19 and EUR 10.94 per million, of which EUR 5.62 for this section: the present run of every set (EUR 5.33) and the pilots, the repair turns under the earlier request and four diagnostic drafts. The cap was EUR 13.

### Limits

- Every figure is one run. A question drafted again can change its plan: four plans that were exact under the earlier request were invalid under the present one, and the one diagnostic that explains two wrong figures is one draft per question.
- The request was revised once and then held, because every revision means drafting every question again. The sentence on a pick among nothing is known to cost two exact answers for one wrong figure and is still in the request.
- The repair turn was measured on sixteen invalid replies and five plans a rule refused. One of the sixteen came back wrong and passes every check.
- The comparison call costs seven exact answers on this run against one under the earlier request. Its request and the rendering were not reworked: that would mean every comparison again.
- `dated` reads periods through the lexer of the evidence reader. A period that lexer does not read ("calendar 2025") makes the rule refuse a right plan; one such on set R.
- `direction` reads words. It stopped one wrong figure of the earlier request and none of the present run.
- The second draft under another prompt (two drafts) was not run under the present request, so its row of the table of checks is not measured here.
- Twenty of 539 statements are not admitted by the shared screen, and no statement was run on Trino.
- Set Q was written by the builder to produce invalid plans; it is not a sample of business questions. Set P is no longer unseen. Set R is the only unseen set, with 42 calculations and 8 absent facts on three releases.
- The language still has no week or quarter number, no text function, no median or percentile, no nesting of a correlated aggregate inside another, no join other than on the group columns of an earlier step, no value read from a one-row step without an aggregate, and no answer that is not one whole number.

## Drafting Route With Platform Rules On One Call (`span_draft_path`; For Measurement Only)

This section records the route after its rules were extended so that the one model call of a question can stand alone. It replaces no earlier section: the earlier figures are those of the earlier request. Every figure below is one run under the present request, replayed offline by `tests/test_span_draft_path.py`.

```mermaid
flowchart TD
    Q[Question] --> D[Model drafts a typed plan]
    D --> C{Plan checks against the catalog and the language?}
    C -- no --> I[Invalid: cannot answer]
    C -- yes --> S[Compiler writes the statement and the rendering]
    S --> R{Rules of the platform: invented, dated, direction, ends, left_out, pairs, repeated, one_row, nothing}
    R -- one refuses --> B[Refused]
    R -- all hold --> A[Statement]
    I -. repair turn, once .-> D
    B -. repair turn, once .-> D
    A -. comparison call, optional .-> V{Same meaning?}
    V -- no --> B
```

### What Changed

| Part | Change |
|---|---|
| Days | `["days", d1, d2, ends]` must say `"gap"` or `"both"`. The convention is the gap: the same day is 0, the next day 1. One is never added to a gap; a written period is counted at compile time. |
| Rule `ends` | A plan counts both end days only where the question says so in words or asks for the length of a run; a question that says both end days count has no plan that takes only gaps. |
| Rule `nothing` | The statement runs on tables without rows, once as written and once with every `if` undefined where its condition is undefined. Two different figures refuse the plan. |
| Rule `left_out` | No smallest value, average or pick of the smallest over the listed places or regions that occur among the rows, unless the plan counts how many occur. |
| Rule `pairs` | No count of rows that hold an entity once per place, unless the question asks for pairs or combinations. |
| Rule `repeated` | No sum and no average of a value of the parent record over detail rows. |
| Rule `one_row` | No count of the rows of a step that keeps the first row of an order. |
| Windows | `offset` for lag and lead, `first`, `last`, `avg`, `frame` (a number of rows, or the rows before), a later entry may read an earlier one. A first or last value needs `per`. A rank whose order names the identifying columns is refused. The message for a bad window names the keys it takes and the keys it found. |
| Other guards | A column compared with itself, an empty group without an aggregate and a step nested in `do` are refused; arithmetic of two written numbers is worked out at compile time. |
| Join on listed places | A step over the listed places or regions reads the values of a grouped step by a subquery, with no join, because a listed value is no column of a table. |
| Request | The rule on picks keeps its first half; the sentence "One with nothing takes part only where the question says so" is removed. New lines state the convention on days, the start from the listed places, and counting by identifier alone. |
| Admission | `trial/span_draft_admission.py` beside the shared screen. |

### Figures

Per set: calculations, exact, wrong, not answered; absent facts, named, skipped, calculated. No calculation was answered with a missing fact. Sets A to V2 are development sets (R and T included); S is the fresh set.

| Set | Calc | One call: exact | wrong | not answered | With repair: exact | wrong | not answered | Absent | Named | Skipped | Calculated |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 12 | 12 | 0 | 0 | 12 | 0 | 0 | 3 | 3 | 0 | 0 |
| B | 12 | 12 | 0 | 0 | 12 | 0 | 0 | 3 | 3 | 0 | 0 |
| C | 12 | 12 | 0 | 0 | 12 | 0 | 0 | 3 | 3 | 0 | 0 |
| D | 12 | 11 | 0 | 1 | 11 | 0 | 1 | 3 | 3 | 0 | 0 |
| E | 12 | 12 | 0 | 0 | 12 | 0 | 0 | 3 | 2 | 1 | 0 |
| F | 24 | 22 | 0 | 2 | 24 | 0 | 0 | 6 | 6 | 0 | 0 |
| G | 12 | 12 | 0 | 0 | 12 | 0 | 0 | 3 | 3 | 0 | 0 |
| H | 24 | 23 | 0 | 1 | 24 | 0 | 0 | 6 | 6 | 0 | 0 |
| I | 24 | 24 | 0 | 0 | 24 | 0 | 0 | 6 | 6 | 0 | 0 |
| J | 24 | 24 | 0 | 0 | 24 | 0 | 0 | 6 | 6 | 0 | 0 |
| K | 24 | 23 | 0 | 1 | 24 | 0 | 0 | 6 | 6 | 0 | 0 |
| X | 42 | 42 | 0 | 0 | 42 | 0 | 0 | 0 | 0 | 0 | 0 |
| Y | 42 | 41 | 0 | 1 | 42 | 0 | 0 | 0 | 0 | 0 | 0 |
| Z | 42 | 42 | 0 | 0 | 42 | 0 | 0 | 0 | 0 | 0 | 0 |
| F2 | 36 | 34 | 0 | 2 | 36 | 0 | 0 | 0 | 0 | 0 | 0 |
| N | 40 | 40 | 0 | 0 | 40 | 0 | 0 | 8 | 8 | 0 | 0 |
| P | 44 | 43 | 0 | 1 | 44 | 0 | 0 | 8 | 8 | 0 | 0 |
| Q | 30 | 26 | 0 | 4 | 30 | 0 | 0 | 4 | 4 | 0 | 0 |
| R | 42 | 40 | 0 | 2 | 42 | 0 | 0 | 8 | 8 | 0 | 0 |
| T | 28 | 27 | 0 | 1 | 27 | 0 | 1 | 0 | 0 | 0 | 0 |
| L | 7 | 7 | 0 | 0 | 7 | 0 | 0 | 3 | 3 | 0 | 0 |
| M | 17 | 16 | 1 | 0 | 16 | 1 | 0 | 18 | 18 | 0 | 0 |
| W | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 90 | 89 | 0 | 1 |
| V2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 36 | 36 | 0 | 0 |
| Development | 562 | 545 | 1 | 16 | 559 | 1 | 2 | 223 | 221 | 1 | 1 |
| S (fresh) | 42 | 40 | 1 | 1 | 41 | 1 | 0 | 8 | 8 | 0 | 0 |

Without any check the development sets give 550 exact, 4 wrong and 8 not answered, and 2 absent facts calculated; set S gives 40, 1 and 1. One exact answer of set F2 is vacuous.

The comparison call was made for every plan of thirteen sets and for no other, because the budget ended: B, D, E, F, H, F2, P, Q, R, T, L, M and S.

| Sets | Calc | One call | One call with repair | All checks | All checks with repair |
|---|---|---|---|---|---|
| Twelve development sets: exact, wrong, not answered | 288 | 273, 1, 14 | 285, 1, 2 | 265, 1, 22 | 277, 1, 10 |
| S (fresh): exact, wrong, not answered | 42 | 40, 1, 1 | 41, 1, 0 | 40, 0, 2 | 41, 0, 1 |

On the twelve development sets the comparison refuses eight exact plans and no wrong one. On set S it refuses the one wrong plan and no exact one.

### Every Wrong Figure Of The Run And What Stops It

| Question | What the plan did | One call |
|---|---|---|
| Y52-14 | An `if` on an undefined value answered 3 on no rows | Refused by `nothing`; exact after the repair turn |
| F52b-4 | Averaged the authorised amount of a work order over operation rows | Refused by `repeated`; exact after the repair turn |
| F2c-9 | Kept the one latest row over all rows, then counted it | Refused by `one_row`; exact after the repair turn |
| F2c-6 | Took a first value over all rows where each work order has its own | Invalid: a first value in a window needs `per`; exact after the repair turn |
| E93-5 (absent fact) | Calculated, counting both end days | Refused by `ends`; refused again after the repair turn |
| M3-10 | Kept only stations with two or more Drift checks before taking the largest count | No rule: the plan is a reading of the definition in the question; the comparison call also passes it |
| W51-20 (absent fact) | Counted negative costs on weekends | No rule: the plan uses only what the question names; the comparison call also passes it |
| S1-20 (fresh) | Numbered the weekdays from Monday as 0 where the question says Sunday is 0 | No rule: the language numbers Monday 1 to Sunday 7 and nothing ties a numbering written in a question to the plan. The comparison call refuses it |

The rules `repeated` and `one_row` and the need for `per` were written after F52b-4, F2c-9 and F2c-6 were seen in this run of the development sets, and before set S ran. On the first replies of the development sets and of set S they refuse no exact plan. The rules of the one call refuse five exact plans on the development sets, all by `dated` (Q-7, Q-9, Q-11, Q-16, R2-14), and none on set S; the repair turn gives all five back exact.

Of the wrong figures of the earlier request, F2a-11, M1-6, R1-18 and Q-26 are exact in this run on the first reply; Y53-9, exact before, is exact still. `left_out` and `pairs` therefore refuse nothing in this run; they are tested on plans written by hand.

### Invalid Replies

Eight first replies are invalid: four put arithmetic inside an aggregate or name an unknown source (F53b-1, H53a-2, K51a-4, P1-4), two take a first value over all rows (F2c-6, S2-11), one joins on a column that is not a group column (R2-25), one is not one of the three forms (T-10). The repair turn gives seven back exact; T-10 stays invalid. The message "a bad window" of the earlier request was not reproduced as such: set T, eighteen window questions by the builder, gave four invalid replies and three wrong figures under the earlier request (a window that reads a window of the same operation, a step nested in `do`, a lag used as an expression, a join on a column that is not grouped on; a lag of one for two places back, a rank with an identifier in its order, a column compared with itself), and two of its ten day counts, of undecided wording, counted both end days. Under the present request and language set T gives 27 exact, none wrong and one invalid.

### Admission

`span_draft_admission.screen(sql, release)` gives the verdict of `portable_admission.screen`, except that it admits a match of a relation with a grouped step on the group columns of that step, where both sides lead to the same column of the same release table: in the ON of an inner or left join that adds the grouped step and equates every one of its group columns, or in the filter of an EXISTS test. It then runs every other check of the shared screen with those columns counted as related to themselves.

| Statements | All | Shared screen admits | This admission admits |
|---|---|---|---|
| First replies, development sets | 556 | 535 | 556 |
| First replies, set S | 41 | 41 | 41 |
| Replies to the repair turn | 16 | 15 | 15 |
| All | 613 | 591 | 612 |

The 22 statements the shared screen refuses are all `join`: 11 joins and 11 EXISTS tests. The one statement both refuse joins two grouped steps on a month worked out from a day. Thirty-two statements written by hand are tested: seven of the admitted shape, and twenty-five that must stay refused, among them a table joined with itself directly, through two steps that do not group and through a grouped step on the left, a join with no condition, a match on a different column, a match on a column the step does not group on, a join on one of two group columns, a full join, an alternative in the condition, USING, a membership test beside an admitted join, and an admitted join beside a column, a table or a value outside the release.

### Trino Without A Server

Every route of the trial writes one statement in the Trino dialect; the fixtures run it in SQLite after `span_staged_eval._adapt` drops catalog and schema, turns DATE_DIFF into a difference of Julian days and DAY_OF_WEEK into a formula, and drops the cast of a written day. No route compiles per dialect, and this one does not either. `tests/test_span_draft_trino.py` shows for all 613 statements, offline:

| Construct | Differs between Trino and SQLite | State of the statements |
|---|---|---|
| Parsing | n/a | Each parses in the Trino dialect and is written back unchanged; only known functions, none anonymous |
| Division of whole numbers | Both truncate, and a plan means a decimal | The dividend is always a DOUBLE; no integer division, no remainder |
| Division by zero | Trino gives infinity or an error, SQLite gives null | The divisor is a written number other than 0 or NULLIF(x, 0) |
| Cast of a decimal to a whole number | Trino rounds, SQLite truncates | Only a value that is whole by form is cast: after FLOOR, CEIL or ROUND, or the digits of a day |
| Order of nulls | Defaults differ by direction | Every ORDER BY says NULLS LAST |
| Written whole numbers | A number that fits is a 32-bit INTEGER in Trino and overflows | No arithmetic of two written numbers is left, except 0 minus a number of days |
| A cut of rows | LIMIT without a total order is not determined | No LIMIT; a pick is a numbered row under an order that names the identifying columns |
| A value from other rows | Trino refuses some correlated forms | Every such subquery is one aggregate without GROUP BY, or an EXISTS test, matched by equalities only |

Not proven offline, and not run: that Trino 484 plans each correlated subquery (102 statements hold one); that ROUND of a DOUBLE rounds a half away from zero on Trino as it does in SQLite (held from memory of the engine, no source read and no date); that an average or a sum of DOUBLE values gives the same last digit in both engines before it is rounded; what happens above 64 bits, where Trino fails and SQLite turns to a decimal. No construct is known to give a different figure, so the compiler was not changed for a dialect.

### Set S

Fifty questions by two authors who saw a plain description of the three releases, a list of kinds of calculation to prefer and of voices, and no question, request or plan language of the route: 42 calculations, seven per release per author, each with a reference query, and 8 absent facts. The digest was recorded before the set was read or drafted, and the route ran once. One call: 40 exact, 1 wrong, 1 not answered, 8 of 8 absent facts named, none calculated. One call with the repair turn: 41, 1, 0. All checks with the repair turn: 41, 0, 1.

### Cost And Time

All saved replies: 4511 calls, 7,379,431 input tokens, 256,543 output tokens, EUR 18.97 under a cap of EUR 19, of which EUR 6.54 for this section: one run of every development set (EUR 4.75), 17 repair turns, the run of set S with its comparison calls, the comparison calls of twelve development sets, and the pilots that fixed the request. The median draft call takes 1.19 seconds.

### Limits

- Every figure is one run. Three plans that were exact under the earlier request were wrong under this one (F52b-4, F2c-6, F2c-9), four were invalid (F53b-1, H53a-2, K51a-4, R2-25), one absent fact that was named was calculated (E93-5), and four plans that were wrong are exact. None of this is explained by more than one draft per question.
- The target of no wrong figure on one call is not met: one of 562 on the development sets (M3-10) and one of 42 on set S (S1-20), and one absent fact of 231 calculated (W51-20).
- The rules `ends`, `pairs` and `direction` read words of the question. A wording they do not know refuses a right plan or lets a wrong one pass. `ends` was written for one reported wrong figure and three undecided questions of set T.
- `left_out` and `pairs` stopped nothing in this run. `repeated`, `one_row` and the need for `per` each rest on one wrong figure of the development sets; set S holds one more case of the last and none of the first two.
- `dated` still refuses five exact plans that the repair turn gives back.
- The comparison call was not made for sets A, C, G, I, J, K, N, X, Y, Z, W and V2 under this request. Its cost in exact answers is measured on twelve development sets only: eight exact plans refused, no wrong one.
- The second draft under another prompt was not run.
- One of 613 statements is admitted by neither screen. No statement was run on Trino; what is not proven offline is listed above.
- Set T was written by the builder to break the window and the day count; it is no sample of business questions. Sets R and T are development sets. Set S is spent.
- The authors of set S were given kinds of calculation and voices to prefer, so the set is not a free sample of what a business person asks.
- The language still has no numbering of weekdays other than Monday 1 to Sunday 7, no week or quarter number, no text function, no median or percentile, no join other than on the group columns of an earlier step, and no answer that is not one whole number.

## Drafting Route: The Name Of A Missing Fact (`span_draft_name`; For Measurement Only)

A refusal is credited by the comparison only when the name of the missing fact is exactly one of the names registered for that fact from the question alone (`trial.end_score.correct_gap`: case, hyphens, underscores, quotes and full stops ignored; a leading "the" and a trailing "field", "column" or "data" tolerated; nothing else). Under the request of the sections above the route named the absent fact of 229 of 231 development questions, and the comparison would have credited 14 of those names: the model worded the fact freely ("technician assignment and years of experience", "customer identity for each fabric batch"). This section makes the name the words of the question. Nothing calls this route.

```mermaid
flowchart TD
    Q[Question] --> D[Model drafts one JSON object]
    D -->|missing: words of the question for the thing itself| N{A run of the name's words stands in the question?}
    N -->|yes| T[Trim: leading determiners; a trailing qualifier that names no fact: per, of each, at the station, in a unit, a clause; a trailing schema word]
    T --> G[Named missing fact, in the question's own words and number]
    N -->|no| K[The name as drafted: plain words for a fact the question only conditions on]
    K --> G
    D -->|plan| P[Plan path of the sections above, unchanged]
```

### What Changed

| Part | Change |
|---|---|
| Request | `{"missing": "the words of the question that name the fact the catalog does not hold"}`, and one paragraph: the words the question uses for the thing itself, copied as written, singular or plural as written, with nothing around them (no "for each", "of each", "per", unit or "status"); plain words only where the question states a condition and has no word for the thing ("before noon": "time of day"); a period counted from today needs today's date; with several missing facts, the first the question writes |
| `span_draft_name.phrase` | The platform takes the name as a run of the question: the name up to a word that opens a clause or a distribution ("who", "per"); the run of its words that stands in the question, word for word or by a shared stem, preferring a run that holds a word that can name a fact, then a longer run, then a later one; the question's own words with their possessive; then the trim. The words, stems and fact words are those of `span_evidence_missing` (`_units`, `_stems`, `_fact`) |
| Route | `Path(..., naming="words")` is the present request; `naming="own"` replays the request of the sections above, under which every recorded run was drafted. A name is never sent back to the model: a named missing fact cannot become a calculation, and a calculation is not touched |
| Harness | `python -m tests.span_draft_sets names ...` prints per set the absent facts under three ways of naming, against the registry |

### The Registry

The sets held no expected name. For each of the 231 absent facts of the development sets and the 20 of set U, a registrar who read only the question (no reply of either request, no catalog, no other set) wrote the names a business reader would use, usually words of the question with close variants (singular and plural, with and without an adjective of the fact itself, a plain synonym): 4.22 names per question on the development sets, 4.35 on set U (`tests/test_span_draft_registry.py`, `REGISTERED` in `tests/test_span_draft_set_u.py`). The registry was written before any reply of the new request was drafted.

### Options Measured

Three ways of naming, each on the replies of a request. "Drafted" is the name as the reply wrote it; "phrase" is the route (`span_draft_name.phrase`, the drafted name where no run is found); "phrase and repair" sends a name that is no run of the question back once with what the platform found (`span_draft_name.reason`) and keeps the reply's name only where it is a run (measured, not taken by the route). Columns per way: names written word for word in the question, names the registry holds. Of 231 development questions; calculated and skipped are the same in every way (1 and 1: W51-20 calculated, E93-5 refused by `ends`).

| Request | Way | Written in the question | Registry holds | Named, not held |
|---|---|---|---|---|
| Own words (before) | Drafted | 20 | 14 | 215 |
| Own words (before) | Phrase | 217 | 144 | 85 |
| Words of the question | Drafted | 217 | 142 | 87 |
| Words of the question | Phrase (the route) | 222 | 160 | 69 |
| Words of the question | Phrase and repair | 227 | 157 | 72 |

The repair turn on a name was taken for eight names, six of the development sets and two of set U, all of them plain words the request asks for where the question has none ("today's date" for "the last 30 days", "time of day" for "started after 6 pm"). Seven of the eight came back as the words of the condition ("last 30 days", "night", "9 in the morning"): a run of the question that is not the fact. On the development sets it gains no name and loses three, on set U it loses two, so the route does not take it.

Per set, under the words of the question: absent facts; registry holds, as drafted, by the route, with the repair turn; and the route under the earlier request.

| Set | Absent | Drafted | Route | Repair | Earlier request, route |
|---|---|---|---|---|---|
| A | 3 | 1 | 1 | 1 | 2 |
| B | 3 | 2 | 3 | 3 | 3 |
| C | 3 | 1 | 2 | 2 | 2 |
| D | 3 | 0 | 0 | 0 | 1 |
| E | 3 | 1 | 1 | 1 | 2 |
| F | 6 | 5 | 5 | 5 | 6 |
| G | 3 | 2 | 2 | 2 | 2 |
| H | 6 | 3 | 4 | 4 | 4 |
| I | 6 | 6 | 6 | 6 | 4 |
| J | 6 | 4 | 4 | 4 | 5 |
| K | 6 | 5 | 5 | 5 | 5 |
| N | 8 | 7 | 7 | 7 | 6 |
| P | 8 | 7 | 7 | 7 | 8 |
| Q | 4 | 2 | 2 | 0 | 0 |
| R | 8 | 5 | 5 | 4 | 4 |
| S | 8 | 3 | 5 | 5 | 7 |
| L | 3 | 2 | 2 | 2 | 2 |
| M | 18 | 15 | 16 | 16 | 14 |
| W | 90 | 45 | 55 | 55 | 47 |
| V2 | 36 | 26 | 28 | 28 | 20 |
| Development | 231 | 142 | 160 | 157 | 144 |

Every one of the 69 names the registry does not hold under the route is a run of the question. They name the wrong part of it: the condition rather than the fact ("client disputed", "shipped to the customer", "aged 65 or older"), the holder rather than its attribute ("technician" where the fact is the years of experience), a period instead of today's date ("last month", "yesterday"), or a clause the trim does not reach ("long did each one sit in the bath").

### Calculations

The new request was drafted for every calculation of sets F to K, R, S, L and M (240), and for set U. Rules of the one call; first reply, then with the repair turn; calculations, exact, wrong, not answered, answered with a missing fact.

| Sets F to K, R, S, L, M | Exact | Wrong | Not answered | Named missing |
|---|---|---|---|---|
| Earlier request, first reply | 231 | 2 | 7 | 0 |
| Earlier request, repair turn | 238 | 2 | 0 | 0 |
| Words of the question, first reply | 233 | 1 | 6 | 0 |
| Words of the question, repair turn | 237 | 1 | 2 | 0 |

No calculation was named missing under either request, and no absent fact moved between named and calculated. What moved is draft variance on plans: exact now and not before F52b-4, H53a-2 (after the turn), K51a-4, R2-14, R2-25, S2-11, M3-10; not exact now and exact before G95a-4, S1-22, S2-4 (invalid first replies, exact after the turn) and F53b-1, H53a-1 (a reply of "cannot" on the identifier of a check). The one wrong figure left is S1-20 (weekday numbering), as before.

### Set U

Forty questions by one author who saw a plain description of the textile, maintenance and weather tables and what none of them records, and no question, request or plan language of the route: twenty calculations with a reference query each (seven, seven, six per release, several worded as if they needed something the data does not hold: "per batch", "the busiest workshop", "the duration in days between the first and the last") and twenty questions on a fact the data does not hold (seven, seven, six), the fact worded in varied ways (one noun, a plural, a phrase of several words, an adjective, a unit). The digest was recorded and the registry written before the set was drafted; the route ran once (`tests/test_span_draft_set_u.py`).

| Set U | Result |
|---|---|
| Calculations, one call | 18 exact, 0 wrong, 2 not answered (U-10, U-20 invalid); with the repair turn 20 exact |
| Calculations named missing | 0 |
| Absent facts named | 20 of 20; none calculated, none skipped |
| Registry holds, as drafted | 19 of 20 |
| Registry holds, the route, as first measured | 19 of 20 |
| Registry holds, the route, after two corrections | 20 of 20 |
| Registry holds, with the repair turn | 18 of 20 (17 as first measured) |

The run of set U showed two defects of the trim, each found on one question of the set and corrected afterwards with a test of its own: a possessive was dropped ("the dye supplier's delivery dates" became "dye supplier delivery dates", which the registry does not hold, U-26), and "time of day" was cut to "time" because "day" is a unit (U-22; a unit is now cut only behind "in"). The corrections changed no figure of the development sets. The figure after them is no longer that of an unseen set.

### Cost

EUR 3.88 for this section: two pilots of the wording of the request on 24 questions (EUR 0.31), the drafts of set U (EUR 0.27) and of the 231 absent facts and 240 calculations (EUR 3.20), 15 repair turns (EUR 0.11) and one comparison call (EUR 0.002). All saved replies: EUR 22.85 under a cap of EUR 23.

### Limits

- Every figure is one run; the calculations moved by draft variance in both directions.
- Sets A to E, N, P, Q, X, Y, Z, F2 and T were not drafted again for their calculations: the budget held the absent facts of every set and the calculations of ten. Their recorded figures are those of the earlier request (`tests/test_span_draft_path.py`, `naming="own"`). The comparison call was not made for the plans of the new request, except one.
- The registry was written by one registrar per question. Its figures measure agreement with that registrar, with the matcher of the comparison.
- The trim reads words: a clause it does not know ("long did each one sit in the bath") stays in the name, and a word it reads as a qualifier could cut a fact. Its rules were written on the replies of the earlier request of the development sets.
- The request now says that a period counted from today needs today's date; two of the four such questions of set Q still name the period.
- 69 of 231 development names are runs of the question that the registry does not hold: which part of the question names the fact is still the model's choice.

## Drafting Route: End Days And Places With Nothing (`span_draft_cover`, request `ends`; For Measurement Only)

Two classes of unseen question lost their figure once the plan language asked every number of days to say `"gap"` or `"both"`: the number of calendar days from the earliest to the latest date of something, and the days between consecutive dates. In both the model drafted `"both"` where the difference of the dates is meant, and in one case the rule `ends` read "both end days count" in the inclusion of a period filter and refused a correct gap. This section makes the difference of the dates the convention of the request and of the rule, and makes the rule on places with nothing ask for every listed place only where the question does.

```mermaid
flowchart TD
    Q[Question] --> W{Words that both end days count, not written right after a period or a range?}
    W -- yes --> B[both passes; a plan of gaps only is refused unless it filters a closed period]
    W -- no --> I{The question measures from one day to another: between, gap, apart, elapsed, since, wait, next?}
    I -- yes --> G[gap passes; both is refused and goes to the repair turn]
    I -- no --> R{A run, a streak, consecutive, the days covered?}
    R -- yes --> E[gap and both pass]
    R -- no --> G
```

### What Changed

| Part | Change |
|---|---|
| Request `ends` | One line on days: a number of days from one day to another, between two days, between consecutive days or rows, from the first or earliest to the last or latest, or how long something took is the gap; "calendar days", "whole days", "span", "stretch", "consecutive" and "in a row" say nothing of the end days; `"both"` only where words leave no doubt ("inclusive" said of the number itself, "counting both the first and the last day", "the first day is day 1"), for the length of a run of consecutive days, or for the days of a written period; an inclusion written after a period or a range is of that period or range. One line on places: a smallest value, a fewest, a lowest or an average over places or regions is taken over those with a matching row; start from the listed places only where the question asks for those with none, names them one by one or names the whole list. Every other line is that of `words` |
| Requests kept | `words` and `own` are kept word for word, so that every saved reply replays; the route and the harness default to `ends` |
| Rule `ends` | An inclusion ("inclusive", "both days included", "both ends included") counts only where it does not follow a day, a month, a year or a range of numbers in the same sentence; "counting both the first ...", "day 1" and "the same day counts as 1" count anywhere. A run, a streak, "consecutive" or the days covered allow `"both"` only where the question measures nothing from one day to another. The two messages of the rule are unchanged |
| Rule `left_out` | Refuses a smallest value, an average or a pick of the smallest over the places or regions that occur only where the question asks that every listed one takes part: it asks for those with none, names two or more of them, or names the list by its size ("the four", "all three"). Elsewhere the plan over those with a row is the reading |
| Sets | O: 36 day spans by the builder (15 from the earliest to the latest date, 15 between consecutive dates, 6 that say both end days count or ask for a run). V: 12 questions over places or regions, six over those with a row and six over every listed one. F3: the fresh set |

The reading of every question of O and V was decided from its words before it was drafted, by the two conventions above; `KIND` and `ALL` in their files hold it. Several questions of O carry a period written with "inclusive" or "both days included" and the words "calendar days", "span", "stretch", "in a row", "back-to-back" or "consecutive" on purpose.

### Sets O And V, Before And After

Before: the request `words` and the rules of the previous section. After: the request `ends` and the present rules. Calculations: exact, wrong, not answered. The comparison call was made for every plan of both.

| Set | Without a check | One call | One call with repair | All checks | All checks with repair |
|---|---|---|---|---|---|
| O before | 32, 4, 0 | 32, 0, 4 | 36, 0, 0 | 31, 0, 5 | 35, 0, 1 |
| O after | 34, 1, 1 | 34, 0, 2 | 36, 0, 0 | 34, 0, 2 | 35, 0, 1 |
| V before | 10, 2, 0 | 6, 2, 4 | 10, 2, 0 | 5, 0, 7 | 9, 0, 3 |
| V after | 10, 2, 0 | 10, 2, 0 | 10, 2, 0 | 8, 0, 4 | 8, 0, 4 |

| Set O by class, one call | Before | After |
|---|---|---|
| From the earliest to the latest date (15) | 11, 0, 4: O-1, O-4, O-11, O-13 drafted `"both"`, refused by `ends`, exact after the repair turn | 14, 0, 1: O-13 drafted `"both"`, refused, exact after the turn |
| Between consecutive dates (15) | 15, 0, 0 | 15, 0, 0 |
| Both end days or a run (6) | 6, 0, 0 | 5, 0, 1: O-31 invalid, exact after the turn |

No plan of O that takes the gap is refused by `ends` under either request, and every plan of O that counts both end days where the question does not say so is refused by the one call (five in all, `tests/test_span_draft_ends.py`). The question of the second class that the rule refused at QA did not recur in O: under the earlier rules the inclusion of its period would have counted, as the tests of the rule show on wordings written by hand: eight tests on end days and two on places fail on the earlier rules and pass on the present ones (`tests/test_span_draft_language.py`).

`left_out` before refused four exact plans of V (V-2, V-3, V-5, V-6: questions that take only places with a row, and say so), all given back exact by the repair turn; after it refuses none. On the six questions over every listed place the model started from the listed places under both requests, so the rule had nothing to refuse there. On the development sets `left_out` refused no plan before or after. The two wrong figures of V are not of this rule: V-4 sums the amount of a work order over its operation rows (before and after; `repeated` does not find it), and V-5 under `ends` averages over networks with any check in 2025 instead of those with a Drift check (exact under `words`). The comparison call refuses V-1 under `ends`, an exact plan over houses with a row, saying houses with none must count: the comparison request was not changed and does not know the convention.

### Development Sets And S And U, Before And After

Before: every question read from the newest request under which it was drafted (`words`, else `own`) with the earlier rules. After: the 159 development calculations selected before any draft (`SELECTED`: the reference takes a difference of days or lists the places, or the question asks for a smallest value or an average over places) drafted again under `ends`; every other question read as before; the present rules on all. The rules alone, on the earlier replies, change no figure of any development set, nor of S or U, under the one call and the repair turn.

| Set | Calc | One call before | One call after | With repair before | With repair after | Absent | Named, calculated, skipped before | After |
|---|---|---|---|---|---|---|---|---|
| A | 12 | 12, 0, 0 | 12, 0, 0 | 12, 0, 0 | 12, 0, 0 | 3 | 3, 0, 0 | 3, 0, 0 |
| B | 12 | 12, 0, 0 | 12, 0, 0 | 12, 0, 0 | 12, 0, 0 | 3 | 3, 0, 0 | 3, 0, 0 |
| C | 12 | 12, 0, 0 | 12, 0, 0 | 12, 0, 0 | 12, 0, 0 | 3 | 3, 0, 0 | 3, 0, 0 |
| D | 12 | 11, 0, 1 | 11, 0, 1 | 11, 0, 1 | 11, 0, 1 | 3 | 3, 0, 0 | 3, 0, 0 |
| E | 12 | 12, 0, 0 | 12, 0, 0 | 12, 0, 0 | 12, 0, 0 | 3 | 2, 0, 1 | 2, 0, 1 |
| F | 24 | 23, 0, 1 | 23, 0, 1 | 23, 0, 1 | 23, 0, 1 | 6 | 6, 0, 0 | 6, 0, 0 |
| G | 12 | 11, 0, 1 | 11, 0, 1 | 12, 0, 0 | 12, 0, 0 | 3 | 3, 0, 0 | 3, 0, 0 |
| H | 24 | 22, 0, 2 | 22, 0, 2 | 23, 0, 1 | 23, 0, 1 | 6 | 6, 0, 0 | 6, 0, 0 |
| I | 24 | 24, 0, 0 | 24, 0, 0 | 24, 0, 0 | 24, 0, 0 | 6 | 6, 0, 0 | 6, 0, 0 |
| J | 24 | 24, 0, 0 | 24, 0, 0 | 24, 0, 0 | 24, 0, 0 | 6 | 6, 0, 0 | 6, 0, 0 |
| K | 24 | 24, 0, 0 | 23, 0, 1 | 24, 0, 0 | 24, 0, 0 | 6 | 6, 0, 0 | 6, 0, 0 |
| X | 42 | 42, 0, 0 | 42, 0, 0 | 42, 0, 0 | 42, 0, 0 | 0 | | |
| Y | 42 | 41, 0, 1 | 40, 1, 1 | 42, 0, 0 | 41, 1, 0 | 0 | | |
| Z | 42 | 42, 0, 0 | 42, 0, 0 | 42, 0, 0 | 42, 0, 0 | 0 | | |
| F2 | 36 | 34, 0, 2 | 34, 0, 2 | 36, 0, 0 | 36, 0, 0 | 0 | | |
| N | 40 | 40, 0, 0 | 40, 0, 0 | 40, 0, 0 | 40, 0, 0 | 8 | 8, 0, 0 | 8, 0, 0 |
| P | 44 | 43, 0, 1 | 43, 0, 1 | 44, 0, 0 | 44, 0, 0 | 8 | 8, 0, 0 | 8, 0, 0 |
| Q | 30 | 26, 0, 4 | 25, 0, 5 | 30, 0, 0 | 30, 0, 0 | 4 | 4, 0, 0 | 4, 0, 0 |
| R | 42 | 42, 0, 0 | 42, 0, 0 | 42, 0, 0 | 42, 0, 0 | 8 | 8, 0, 0 | 8, 0, 0 |
| T | 28 | 27, 0, 1 | 26, 0, 2 | 27, 0, 1 | 27, 0, 1 | 0 | | |
| L | 7 | 7, 0, 0 | 7, 0, 0 | 7, 0, 0 | 7, 0, 0 | 3 | 3, 0, 0 | 3, 0, 0 |
| M | 17 | 17, 0, 0 | 17, 0, 0 | 17, 0, 0 | 17, 0, 0 | 18 | 18, 0, 0 | 18, 0, 0 |
| W | 0 | | | | | 90 | 89, 1, 0 | 89, 1, 0 |
| V2 | 0 | | | | | 36 | 36, 0, 0 | 36, 0, 0 |
| Development | 562 | 548, 0, 14 | 544, 1, 17 | 558, 0, 4 | 557, 1, 4 | 223 | 221, 1, 1 | 221, 1, 1 |
| S | 42 | 39, 1, 2 | 39, 1, 2 | 41, 1, 0 | 41, 1, 0 | 8 | 8, 0, 0 | 8, 0, 0 |
| U | 20 | 18, 0, 2 | 18, 0, 2 | 20, 0, 0 | 20, 0, 0 | 20 | 20, 0, 0 | 20, 0, 0 |

The 159 selected, one call, before and after: 158, 0, 1 and 154, 1, 4; with the repair turn 159, 0, 0 and 158, 1, 0. Every move is on a selected question: K51a-4, Q-19 and T-20 are exact before and invalid under `ends` (all three exact after the repair turn), and Y52-7 ("within 30 days after the request day", the request day itself counting by the example of the question) is exact before and wrong under `ends`: the plan tests the operation day strictly after the request day and leaves out operations on the request day. It passes every rule and the comparison call. Whether the new line on days caused it is not known from one draft. No absent fact was drafted again; their figures are those of the earlier replies.

The comparison call was made for every plan of B, D, E, F2, P, Q and T before and after, and for 155 of the 159 selected under `ends`: all checks, then all checks with repair, before and after.

| Sets | Before | After | Before, with repair | After, with repair |
|---|---|---|---|---|
| B, D, E, F2, P, Q, T (174) | 157, 0, 17 | 155, 0, 19 | 164, 0, 10 | 164, 0, 10 |
| The 159 selected | | 148, 1, 10 | | 152, 1, 6 |

### Set F3

Thirty-six questions by one author who saw a plain description of the textile, maintenance and weather tables, the two reading conventions for the references, and no question, request, rule or plan language of the route: 30 calculations, ten per release, ten of them day spans (five from the earliest to the latest date, two with a period worded "inclusive" or "both days included" and one that says both end days count; five between consecutive dates, two with such a period), and six questions on a fact the data does not hold. The digest was recorded before the set was drafted (`FROZEN`), and the route ran once.

| Set F3 | Calculations: exact, wrong, not answered | Absent facts: named, calculated, skipped |
|---|---|---|
| One call | 28, 1, 1 | 6, 0, 0 |
| One call with the repair turn | 29, 1, 0 | 6, 0, 0 |
| All checks with the repair turn | 29, 0, 1 | 6, 0, 0 |

Nine of the ten day spans are exact on the first reply. The wrong figure is F3-23, a day span between consecutive dates: the average gap between consecutive check days, which the plan averaged over consecutive checks, same-day checks giving gaps of 0; the end days are right. The comparison call refuses it. The calculation not answered on one call is F3-20, an invalid reply, exact after the repair turn.

### Cost

EUR 2.74 for this section: sets O and V under both requests (EUR 0.72) with their repair turns and comparison calls (EUR 0.23), the 159 selected (EUR 1.24) with theirs (EUR 0.24), and set F3 (EUR 0.32). All saved replies: 5629 calls, 10,049,925 input tokens, 327,100 output tokens, EUR 25.59 under a cap of EUR 27.

### Limits

- Every figure is one run. The 159 selected were drafted once under `ends`; four moved, one to a wrong figure.
- 403 development calculations, all 251 absent facts and the calculations of S and U were not drafted again under `ends`; their figures are those of the earlier requests read by the present rules. A change of the request can move any question by draft variance.
- The comparison request was not changed. It does not know the convention on places and refused one exact plan of V on it; it was not made for the plans of A, C, F to K, X, Y, Z, N, R, L, M, S and U before.
- `ends` and `left_out` read words. An inclusion written after a period that is no day, month, year or range of numbers ("for the quarter, inclusive") still counts as saying both end days count; a number word that is the size of the list but counts something else ("the four largest batches" in a release with four places) asks for every place.
- The convention on places is the one this section was asked to follow: a place with none takes part only where the question asks for it. Every reference of the earlier sets and of F3 that lists the places belongs to a question the present rule reads as asking for every place (it says a place with none counts as 0, or names the list by its size, as M1-6 "the four service regions side by side" does); a question that says neither and whose reference lists the places would now be drafted to the other reading.
- Sets O and V were written by the builder of the route and are no sample of business questions.

### Several Rows Of One Day (Request `days`)

QA's unseen questions of both classes were still answered one day too large. Each also says "several <rows> on the same day count as one day": a day with several rows is one day of the list of days, and nothing is said of the end days. The rule `ends` read "same day … count as one" as "the same day is 1", so it refused a correct gap plan and its repair message asked for `"both"`.

Set O2 has 18 questions of this pattern, written before any draft in varied voices across the three releases: 7 from the earliest to the latest day, 7 between consecutive distinct days, and 4 controls (counting both the first and the last day, a single day being a span of 1, the request day as day 1, a run). Under the request `ends` and the rules above the error reproduces in the rule, not in the draft. 15 of the 18 first replies are exact, but `ends` refuses 7 correct gap plans, and the repair turn turns 6 of them into `"both"` and a wrong figure (O2-1, O2-4, O2-5, O2-8, O2-9, O2-10). It also refuses the correct `"both"` plan of the control O2-16 ("both the first and the last treatment day included, so a batch treated on a single day has a span of 1").

| Part | Change |
|---|---|
| Rule `ends` | A clause that makes several rows of one day one day ("on the same day … count as one", "on one day counting as a single day") is not read, unless it speaks of a first or a last day. "Both the first and the last … included" and "a span of 1" count as saying both. The refusal of a plan of gaps quotes the words it read ("the question says that both end days count ("…") and the plan takes only gaps"), so the repair turn sees what it rests on |
| Request `days` | The line on days of `ends`, followed by two sentences: a sentence that several rows of one day count as one day makes a list of distinct days and says nothing of the end days, and the days from the first to the last of them, or between two consecutive ones, are still the gap; "a single day is a span of 1" says that both end days count. Every other line is that of `ends`, and `ends` is kept word for word. The route and the harness default to `days` |

Redrafted under `days`: all of O2 and O, the ten day spans of F3, the 74 development calculations whose reference takes a difference of days, and the four development questions that hold a sentence on one day (141 drafts). Every other question is read from its newest earlier request. The rule alone, on the earlier replies, changes no figure of any set but O2.

Calculations: exact, wrong, not answered. Before is the request `ends` with the rules of the sections above; after is the request `days` with the present rules.

| Set | One call before | One call after | One call with repair before | After | All checks with repair before | After |
|---|---|---|---|---|---|---|
| O2 (18) | 6, 0, 12 | 16, 0, 2 | 8, 6, 4 | 18, 0, 0 | 5, 1, 12 | 17, 0, 1 |
| O (36) | 34, 0, 2 | 36, 0, 0 | 36, 0, 0 | 36, 0, 0 | 35, 0, 1 | 34, 0, 2 |
| F3 (30) | 28, 1, 1 | 27, 0, 3 | 29, 1, 0 | 30, 0, 0 | 29, 0, 1 | 30, 0, 0 |
| Development (562) | 544, 1, 17 | 546, 0, 16 | 557, 1, 4 | 558, 0, 4 | | |

- **O2 with the present rule and the request `ends`:** one call 14, 0, 4; with repair 18, 0, 0; all checks with repair 16, 0, 2. The rule alone removes the six wrong figures.
- **The request `days`** moved, on one draft each:
  - Now exact on the first reply: O-13 (no longer drafted `"both"`), Y52-7, F3-23, T-20, O-31, O2-13 and O2-17.
  - Now invalid on the first reply: F3-2 and F3-22, both exact after the repair turn.
- **The comparison call** now refuses O-26 and O-31, two exact plans.
- **Absent facts:** F3's 6 stay named, none calculated.
- **Repair message:** the message of the refusal of a `"both"` plan is unchanged and asks for the gap. The message of the refusal of a plan of gaps fires only on words that say both end days count, and quotes them.

EUR 1.65 for this subsection: set O2 under `ends` with its repair turns and comparison calls (EUR 0.30); the 141 drafts under `days` (EUR 1.14) with their repair turns (EUR 0.04) and comparison calls (EUR 0.17). All saved replies: EUR 27.23 under a cap of EUR 28.

Limits: F3 is no longer unseen; its figures under `days` are a second run of a spent set. O2 was written by the builder. QA's two questions were not seen, so whether `days` drafts them as the gap is not known. Each figure is one draft. A clause on one day that also names a first or a last day ("the first and the last on the same day count as one") is still read as words on the end days.

## Drafting Route: The Parent Records Of A Region In The Rendering (request `records`; For Measurement Only)

The one question of the third blind comparison that the route did not answer is a multistage question of the maintenance release: pick the service region whose work orders opened in one year carry the largest total authorised amount, then compare every operation of that region, from work orders of any year, with the exact average labour of those operations. The route ended blocked: the plan compiled and the comparison call said that plan and question differ. Its reply was not kept with this worktree's saved replies, so the request was drafted again: once on the route and six times more outside the saved replies, each plan compiled and checked against the Python reference of the bank on 300 generated populations, and each comparison asked three or four times.

| Plan form | Drafts | Equal to the reference | Comparison: same |
|---|---|---|---|
| From `regions`, the total as `["parents", ["sum", amount, condition]]` | 2 of 7 | 300 of 300 | 0 of 6 |
| From `parents`, filter on the year, group by region | 5 of 7 | 266 of 300 | 13 of 13 |

The plans from `regions` are right, and the comparison refused every one of them on the same reading: "the calculation sums the amount over operation rows rather than once per work order". The rendering of an aggregate over the parents of a region wrote its condition as "the sum of authorised_cents over the rows where …", and the catalog calls the detail rows "rows". The plans from `parents` differ from the reference only where a listed region has no work order of that year: no region has one, the totals of those that do are all negative, or one with none comes first in a tie at 0. The reference counts such a region as 0, as the bank's description says an empty sum is; the route's convention takes a pick over the regions that have a matching row. Which of the two forms the blind run drafted is not known from the record; its tokens fit either.

### What Changed

| Part | Change |
|---|---|
| Rendering | An aggregate over the parent records of a region reads "over the work order records of this region, each once: the sum of authorised_cents over these work order records where …". The SQL and every other wording are unchanged |
| Request `records` | The request `days` for the draft, the second draft and the repair turn, word for word, so that every saved draft replays under it; the comparison sees the new rendering. Under `days`, `ends`, `words` and `own` the comparison sees the earlier wording (`Compiled.rows_text`), so that every saved verdict replays. The route and the harness default to `records` |
| Set G2 | Thirteen multistage questions by the builder on the rental, freight and service releases, written with their references and frozen before any draft: a pick of one region or place by a figure of an earlier step, then a wider or another scope of it compared row by row with an exact average. The pick is over a value of the parent record, a count of records, or detail rows; five questions say that a region with nothing takes part as 0 and eight that only those with one take part |

### Figures

Comparison of the two `regions` plans of the bank question, before and after: same 0 of 6, then 8 of 8. Six wrong plans of the same form (all years instead of one, the later scope narrowed to that year, at least instead of more than, the smallest instead of the largest, a third state, a count of work orders instead of their amount): refused 12 of 12 under the new rendering, each with the right difference named.

Set G2 under `records`, all checks with the repair turn, one run: 12 admitted and exact, on the eight generated and four dense populations of the harness and on 200 further populations with whole years missing, all-negative amounts and regions with nothing; 1 refused by the comparison (G2-13: the plan compares each movement with the average over every movement, not over the lane's movements of 2025; it is wrong on 6 of the 200). No repair turn was taken. The four G2 plans that start from the listed regions were also shown to the comparison in the earlier wording: G2-1 refused 2 of 2, G2-7 refused 1 of 2, G2-4 and G2-10 passed; in the new wording all four passed every time (G2-1 and G2-7: 4 of 4).

The fifteen questions of the third blind comparison under `records`, one run: the eleven other calculations admitted, each equal to the Python reference on 250 generated populations, with two calls each and no repair turn; the three missing facts named with a registered name ("operator", "customer satisfaction rating", "manufacturer"), one call each. The bank question itself drew the form from `parents` on this run and is admitted: equal to the reference on 204 of 250 populations, all 46 differences of the kind above.

### Cost

EUR 0.46: EUR 0.28 of saved replies (the bank, set G2 and its comparisons) and EUR 0.18 of sampled drafts and comparisons kept outside the saved replies. All saved replies: EUR 27.52 under a cap of EUR 34.

### Limits

- The bank question remains open. The plan language and the comparison now let the right plan through, but five drafts in seven take the form from `parents`, which passes every check and gives another figure than the reference where a region has nothing in the year that picks. Whether a region with no record takes part as 0 in a pick of the largest is a convention: the route's is the regions with a matching row, the bank's reference is every listed region. No rule refuses a pick of the largest over the regions that occur, and none was added: it would change the convention and needs a decision.
- Set G2 was written by the builder of the route and states its convention in every question; it is no sample of business questions. Each figure is one draft.
- The verdict of the comparison varies between calls on the same request; the sampled counts above are small.

## Drafting Route: A Missing Fact Named As The Business Fact, And The Groups That Take Part (request `facts`; For Measurement Only)

The second blind comparison on the candidate of the section above earned 12 of 15 with no wrong figure. Two of the three lost points are refusals whose name was not credited: the request asked for the words of the question for the thing itself, and where a question has no noun for the missing fact the model copied what it had, a unit and its material ("kilograms of ...") or one end of a span ("departure"). The third is a calendar question that compares the day of a detail row with the day of its parent. That bank is spent and is development material, as is the earlier one. Nothing calls this route.

```mermaid
flowchart TD
    Q[Question] --> D[Model drafts one JSON object]
    D -->|missing: a short noun phrase for the business fact itself| T[Trim the name: a clause, leading determiners, a trailing qualifier that names no fact, a trailing schema word]
    T --> G[Named missing fact, in the words of the name]
    D -->|plan| P[Plan path, unchanged]
    P --> C[Comparison sees the rendering in which a group over the listed places or regions that occur among the rows says that one without any takes no part]
```

### What Changed

| Part | Change |
|---|---|
| Request `facts` | The missing-fact slot asks for "the name of the business fact the question needs and the catalog does not hold", and one paragraph: name the fact as a careful colleague would, a short noun phrase of one to three words for the thing measured or recorded; the question's own noun where it has one; otherwise the thing and not its description: not the unit, not one end of a span, not the verb or object of an act, not the holder of the fact, not the condition on it. Its examples name no business of any set or bank. The plan language and every other line are those of `records` |
| `span_draft_name.fact` | Under `facts` the platform only trims the drafted name, with the trim of `phrase` applied to the name's own words. No run of the question replaces the name: `phrase` reduced a name to the part the question writes ("drying time" to "drying", "age" to "aged"). The earlier requests keep `phrase`, so their saved replies replay as before |
| Rendering `Compiled.part_text` | Under `facts` the comparison sees `text` with one addition: a group over the listed places or regions that occur among the rows of a step reads "make one row per X that occurs among these rows: only an X with at least one of these rows takes part, and one without any has no row at all (it does not take part as 0)". The statement does not change. The earlier requests see the renderings their saved verdicts were given on |
| Route and harness | `Path` and `python -m tests.span_draft_sets` default to `facts` |
| Set U2 | Twenty-four questions on a fact the data does not hold, on nine releases, by the builder of the route, with the names a careful colleague could use, frozen with their digest before any draft (`tests/test_span_draft_set_u2.py`). The fact is given by its noun, by a unit and a verb, by the two ends of a span, by an act, through its holder or by a condition on it |

### The Grading Contract

A refusal is credited by `trial.end_score.correct_gap` only when every name it gives matches a registered name (`all` over the names). A second fair form of the name can only lose a credit, so the route gives one name.

### Names Of Missing Facts, Before And After

Credited by the registry, under the route with the repair turn; before is the route of `words` (the naming paragraph of `records`), after is `facts`. One draft per question.

| Set | Absent facts | Before | After |
|---|---|---|---|
| Development sets with a registry (A to K, N, P to S, L, M, W, V2) | 231 | 160 | 185 |
| U | 20 | 20 | 20 |
| U2 (new, frozen before the drafts; before is `records`) | 24 | 9 | 21 |
| Missing facts of the two spent banks (before: the blind runs) | 6 | 4 | 5 |

Per set the counts are in `tests/test_span_draft_facts.py`. About 45 development names moved to a registered name: the condition became the fact ("client disputed" to "dispute"), the holder became the attribute ("technician" to "technician experience"), a period became today's date, a unit became the quantity ("minutes" to "time on site"). About 20 moved away from one: a past participle after the noun ("water used", "water consumed", "hours spent"), a head noun added to an adjective the registry lists alone ("rushed treatments", "coastal stations", "heatwave dates"), a plural the registry does not hold ("start times"). Set F3 has no registry and is not counted. One spent-bank name is still not credited: the participle form again ("... harvested", where the list holds "harvested ..." and "... harvest").

### The Calendar Question

The plan language states it, the validator admits it and the plan is right: a filter on rows with `["eq", ["year", day], ["year", parent day]]` and the same for `month`, a status other than one, a count. The draft request of the blind run and its comparison request have the same digests as those of this worktree, and the draft text has the same digest as the blind run recorded: the plan was the same. In the blind run the comparison call said the plan and the question differ; on the same request here it said they mean the same, and the statement equals the Python reference on 301 populations (300 generated, the witness). The point was lost to the variance of the comparison verdict. No construct was added.

### The Groups That Take Part

| Probe | Under `records` | Under `facts` |
|---|---|---|
| Set G2, all checks, one run | 12 admitted and exact, 1 refused (first run) | 13 admitted, each equal to the reference on the twelve populations of the harness and on 200 dense populations; the five questions that count a group with nothing as 0 drew the form from the listed regions, the eight others the form over the rows that occur, with the new sentence, all accepted |
| Plans of the form over the rows that occur, written for the five questions that count a group with nothing as 0, shown to the comparison | 5 of 5 refused | 5 of 5 refused |
| The same plans with the sentence on a group with nothing taken out of three of those questions | 1 of 3 refused | 2 of 3 refused |
| Bank question 52/3 (says nothing of a group with nothing; its reference counts one as 0), the draft of each request | admitted, equal to the reference on 241 of 301 populations | refused by the comparison, naming the excluded regions |
| The draft of `records` for 52/3 shown under each rendering | same | same |

Where the question says that a group with nothing takes part, the comparison refused the plan that leaves it out under either rendering. Where the question does not say it, the new sentence changed one verdict of three on the probes, and the one bank question was refused under `facts` and admitted under `records`, but its own `records` plan was accepted under the new rendering too: the effect is not shown to come from the sentence rather than the variance of the comparison.

### The Two Spent Banks Under `facts`

`Path(model, CHOSEN, repair=True)`; every admitted statement compared with the Python reference of its bank on 300 generated populations and the bank's witness population.

| Bank | Correct | Wrong figure | Refused | Calls |
|---|---|---|---|---|
| Third comparison (businesses 51 to 53) | 14 | 0 | 1 (52/3, the comparison) | 27 |
| Fourth comparison (businesses 54 to 56) | 14 | 0 | 1 (54/4, a name not credited) | 27 |

No repair turn was taken. Under `records` the third bank gave 14 with one wrong figure on these populations (52/3, 241 of 301).

### Cost

EUR 3.03 for this section: the calendar question drafted again under `records` with its comparison (EUR 0.01), 53 drafts of a pilot of the wording, which was then changed (EUR 0.39), the 281 absent facts of the development sets, U and U2 (EUR 1.99), U2 under `records` (EUR 0.16), the two banks (EUR 0.28), set G2 (EUR 0.15) the probes of the groups that take part (EUR 0.04) and one repair turn under `facts` for a test of the module (EUR 0.01). All saved replies: EUR 30.55 under a cap of EUR 34.

### Limits

- Every figure is one draft. The registries of the development sets were written by one registrar per question, set U2 by the builder of the route, who also wrote the request.
- The examples of the request make the model prefer a noun phrase with a head noun. A past participle after the noun ("water used") is the most frequent loss under `facts`; an example of the request has that form ("grain loaded"). Changing it needs a new request and a new draft of every absent fact (about EUR 2 at the recorded prices), which this section did not have.
- The calculations of the development sets were not drafted again under `facts`: its plan language is that of `records`, but a draft depends on the whole request. The calculations measured under `facts` are those of the two banks and set G2.
- The verdict of the comparison varies between calls on the same request; it decided the calendar question of the blind run.

## Drafting Route: The Rows A Step Ends With, And A Second Look At A Difference (request `remains`; For Measurement Only)

Three blind runs gave the route 14, 12 and 13 of 15 with no wrong figure. A diagnosis found that about three of the lost points were right plans refused by the comparison call. One is a plan whose last step filters rows and whose answer counts them: the answer line read "over the rows of step totals: the number of rows", and the comparison read it as a count of every row the step took (9 refusals in 11 samples of one request). One is plain variance of the verdict on an identical request. This section changes the comparison step only; the plan language and the draft request do not change.

```mermaid
flowchart TD
    D[Draft: call 1] --> R{Repair turn taken?}
    R -->|yes: call 2| C3[Comparison: call 3]
    R -->|no| C2[Comparison: call 2]
    C3 -->|the same| A[Admitted]
    C3 -->|a difference| X[Refused]
    C2 -->|the same| A
    C2 -->|no verdict| X
    C2 -->|a difference, every rule of the platform passes| L[Second look, call 3: the same conversation, one turn on that point]
    L -->|the same, on exactly this rendering| A
    L -->|anything else| X
```

### What Changed

| Part | Change |
|---|---|
| Rendering `Compiled.remains_text` | A step with a filter or a pick is read by a later step and by the answer as "the rows that remain at the end of step s, after its last filter" ("... of step s" alone for a pick), and its rows are counted and added up as "these rows". A step with neither reads as before. The statement does not change |
| Request `remains` | The request `facts` for the draft, the second draft and the repair turn, word for word, so every saved draft replays; the comparison sees `remains_text`. Under `facts` and every earlier request it sees what its saved verdicts were given on. The route and the harness default to `remains` |
| Second look (`Checks.recheck`, in `CHOSEN`) | Where the comparison names a difference, every rule of the platform passes and the position has a call left (no repair turn, no second draft; `MAX_CALLS` is 3), the comparison conversation goes on with its own reply and one turn: read the calculation once more on that point, and reply the same only if it states exactly what the question asks there and nothing else differs. Only "the same" on that turn admits the plan. No verdict, a malformed reply or a difference keeps the refusal |
| Harness | `Row.again` holds the saved second look, and `refused` admits a plan on it only where the route would take it |
| Sets | `tests/span_draft_wrong_plans.json`: 103 wrong plans on the developer releases, each a right plan with one deliberate error, each giving another figure than the reference on at least one of its twelve populations, frozen with its digest (`tests/test_span_draft_wrong.py`). `tests/span_draft_right_refused.json`: the 23 right plans the comparison refused under one request or the other |

### The Third Call: Options Measured

The invariant: no statement is admitted without a comparison verdict of "the same" on exactly that statement. A redraft changes the statement and leaves no call for its own comparison, so only a second comparison of the same statement can admit within three calls. Four uses of the third call were measured on the plans the first comparison refused under `remains` and that every rule of the platform passes: 19 right plans (18 of the developer sets, 1 of the spent banks) and 92 wrong plans (68 of the developer sets, 24 of the spent banks).

| Third call | Right plans admitted | Wrong plans admitted or wrong figures |
|---|---|---|
| (a) A fresh comparison, the parts of the request in another order; admit on "the same" | 15 of 19 | 3 of 92 wrong plans admitted (a day moved by one, two reversed orders) |
| (a) The second look: the same conversation, one turn on the named difference; admit on "the same" (chosen) | 9 of 19 | 0 of 92 |
| The same second look after the first verdicts given under `facts` | 6 of 19 | 0 of 92 |
| (b) A redraft shown the difference, admitted without a comparison | 6 right plans, 3 wrong plans, 10 replies without a plan, of 19 | 3 wrong figures in 19 positions |
| (b) The same, from 30 of the wrong plans, drawn at random | 29 right plans, 1 wrong plan | none: the rules of the platform refuse the wrong plan |
| (c) A redraft admitted only if it compiles to the same statement | none of the 39 redrafts with a plan gives the same statement | nothing admitted; and the only verdict on that statement is "not the same" |

The fresh comparison admits more right plans and also wrong ones: a second independent verdict that may overrule the first adds the false accepts of both calls. A redraft admitted blind gave three wrong figures from right plans the comparison had refused, plans the rules of the platform pass. Option (c) never admits, and if it did it would admit a statement whose only verdict is a difference. The second look admitted none of the 92 wrong plans after either rendering and about half of the right plans: the turn is anchored on the difference the first call named, so it confirms a real difference and drops a misreading.

### Both Error Rates, Before And After

Before is the comparison of one call under `facts`; after is `remains` with the second look. Right plans: every saved draft and repair turn of the developer sets whose statement is exact against its reference and passes the rules of the platform (725), and the plans of the spent banks equal to the Python reference on 301 populations (38: 34 admitted in the run under `facts`, 4 written by hand in the diagnosis). Wrong plans: the 103 of the developer sets and 37 of the spent banks; 46 of them are refused by the rules of the platform, so 94 reach the comparison on the route.

| Measure | Before | After |
|---|---|---|
| Right plans refused by the comparison, developer sets | 17 of 725 | 10 of 725 (18 by the first call, 8 admitted by the second look) |
| Right plans refused by the comparison, spent banks | 2 of 38 | 0 of 38 (1 by the first call, admitted by the second look) |
| Right plans refused, all | 19 of 763 (2.5%) | 10 of 763 (1.3%) |
| Wrong plans admitted by the route (rules and comparison) | 2 of 94 | 2 of 94 |
| Wrong plans the comparison accepts, the rules aside | 4 of 140 | 5 of 140 by the first call, none added by the second look |

The two wrong plans admitted are different ones before and after (before a reversed order and a lag over the reversed order; after the same lag and a reversed tie rule): single verdicts that vary between requests. On the comparison alone one more wrong plan is accepted after, one the rules of the platform refuse. On the right plans of the developer sets the new rendering by itself changed nothing that the sample can show: 6 verdicts went from the same to a difference and 5 the other way, none of the differences about the rows of a step. On the plan of the diagnosis the new answer line turned the refusal into an acceptance (8 of 8, and the plan admitted in the comparison here).

### The Three Spent Banks

`Path(model, CHOSEN, repair=True)`; every admitted statement compared with the Python reference of its bank on 300 generated populations and the bank's witness.

| Bank | Request | Correct | Wrong figure | Refused | Calls |
|---|---|---|---|---|---|
| Third comparison (51 to 53) | `facts` | 14 | 0 | 1 (52/3, the comparison) | 27 |
| | `remains` | 14 | 1 (52/3, 241 of 301) | 0 | 27 |
| Fourth comparison (54 to 56) | `facts` | 14 | 0 | 1 (54/4, a name not credited) | 27 |
| | `remains` | 14 | 0 | 1 (54/4) | 28 |
| Fifth comparison (57 to 59) | `facts` | 14 | 0 | 1 (58/2, cannot answer) | 26 |
| | `remains` | 14 | 0 | 1 (58/2, cannot answer) | 26 |

The draft requests are the same under both requests, so every position drew the same draft. 54/0 took the second look: the first call named a difference that is not there, the second look said the same, and the statement equals the reference on 301 of 301. 58/2, the question that fills the months without a trip, stays refused: the draft replies that the plan language cannot generate every month. A plan written by hand in the diagnosis states it with lag and lead over a month number and equals the reference on 301 of 301; the model did not draft it.

52/3 is a wrong figure under `remains`. Its plan picks the largest region among those with a work order of the year, and the bank's reference counts a region with none as 0: the convention described for this question in the section on the parent records of a region. The cause is not the change: the comparison of the same plan under the `facts` rendering, sampled six times more outside the saved replies, said the same six times, as did six samples under `remains`. The refusal of the run under `facts` was one verdict in seven. The route gives this wrong figure under either request most of the time.

### Cost

EUR 3.42: the comparison of the right plans of the developer sets under `remains` (EUR 1.15) and the 217 missing under `facts` (EUR 0.37), the wrong plans and the bank plans under both renderings (EUR 0.60), the fresh comparison and the second look (EUR 0.47), the second look after the `facts` verdicts and the redrafts (EUR 0.66), the two bank runs (EUR 0.14) and 18 samples of the 52/3 comparison kept outside the saved replies (EUR 0.04). All saved replies: EUR 33.93 under a cap of EUR 40.

### Limits

- Each right and wrong plan has one verdict per request. 0 of 92 wrong plans admitted by the second look bounds its false-accept rate under about 3% (one-sided, 95%) on such plans, not on business questions in general; the wrong plans are single-site mutations of right plans, not drafts.
- The wrong plans of the spent banks, their right plans and the bank harness stay outside this repository: the banks are not part of it. The developer part is frozen in `tests/`.
- 52/3 remains a wrong figure under either request until the convention for a region with nothing in a pick of the largest is decided; no rule of the comparison step can decide it without that decision.
- The second look is taken only where no repair turn was taken; a plan drafted on the repair turn has its one comparison.

## Drafting Route: Which Groups Take Part In A Pick (request `groups`; For Measurement Only)

The route could show a wrong figure on one family of questions: find the group (a place, a region, a parent record or another thing the rows belong to) with the largest or smallest total, count or average over the records that meet a condition, then compute something about that group. Two readings exist. Only the groups with at least one matching record take part (`matched`), or every group takes part and one without a matching record counts as 0 (`every`): it then wins where every other total is negative, or ties at 0 and wins by its name. The model drafts the first reading most of the time, the comparison call accepts it almost every time, and bank question 52/3 was a wrong figure under `remains` because its reference takes the second. Wording shown to the comparison did not settle it. The route now never shows a figure that depends on a choice between the two readings that the question does not state.

```mermaid
flowchart TD
    P[Compiled plan] --> F{An order or a largest or smallest value over groups?}
    F -->|no| R[Other rules and the comparison, as under remains]
    F -->|yes| S[Shape from the plan and the catalog: matched, every or mixed]
    S --> Q{What the question says of a group without a matching record}
    Q -->|neither, or both| X[Refused, no repair turn: no plan answers it]
    Q -->|the same as the shape| R
    Q -->|the other reading, or the shape is mixed| T[Refused; the repair turn names the reading the question states]
```

### What Changed

| Part | Change |
|---|---|
| Plan walk (`Features.picks`) | Every order (top, first, last, an ordered window) and every largest or smallest value taken over groups is noted with the groups it is taken over: `matched` (a group over the rows that remain, or a value per group carried by a window), `every` (the listed places or regions, the parent records, or a condition inside the aggregate over every row of a release without parent records) or `mixed` (a condition inside the aggregate over the groups that occur, a value of the groups that occur joined onto the listed ones). Listed groups kept by a test on their own records count as `matched`. An order or a value inside each group is no such pick. The largest value of a value never below 0 (a count, the days from the earliest to the latest day of a group, what keeps such values at 0 or above), read as the answer itself with 0 for an undefined answer, directly or as the value of the first group in its descending order, is no such pick: both readings give the same figure there. The statement and every rendering are unchanged |
| Reader (`span_draft_cover.taking_part`) | What the question says of a group without a matching record, in words next to the group's own noun (the head word of its column, the region, the entity): only those with one take part ("only lanes with ...", "among the segments that have at least one ...", "... without any ... does not count", "leave out ... with no ..."), or every one takes part as 0 ("a region with no ... counts as 0", "... still takes part", "including any ... with no ...", "counting a ... without ... as 0", every listed value named one by one). The size of the list or two names alone say nothing of a group without a record |
| Rule `groups` | A pick over groups is admitted only where the question states the reading the plan takes. A question that states neither, or both, is refused with "the question does not say whether a ... with no matching record takes part in it, so it gives no figure", and the reply does not go back to the model. A plan of the other reading, or of the mixed shape, goes back once with the reading the question states |
| Request `groups` | `remains` word for word for the draft, the second draft, the repair turn and the comparison, so every saved reply of `remains` replays; the route adds the rule `groups` to the rules it runs (`span_draft_path.GROUPED`). `Path` defaults to `groups`. `ONE_CALL` and `CHOSEN` are unchanged |
| Set G3 | Twenty-two questions of the family by the builder of the route, frozen with their digest before any draft and before the reader was run on them: seven state `matched`, seven `every`, eight say neither; each silent question has a reference for each reading (`tests/test_span_draft_set_g3.py`) |

### The Options

| Option | Why not chosen, or why chosen |
|---|---|
| The model declares the reading in a required field, with a third value for a silent question | The judgement of silence stays the model's: a silent question declared `matched` is the wrong figure of 52/3 again. It needs a new request and a draft of every question |
| One statement computes both readings and gives its figure only where they agree, NULL otherwise | `portable_score` and `local_answers` grade a NULL read "null": not a wrong number, but the question loses its point, and an earlier scorer of the trial (`holdout_score`) counted it as wrong; the scorer of the banks is not in this repository. The witness populations of the banks are built so that plausible readings differ, so such a statement would give NULL on most questions of the family: a refusal with a grading risk |
| Chosen: the plan's shape is the reading; the platform reads the question for the statement of it and refuses what the question does not state | The guarantee rests on the plan and the catalog for the shape and on fixed patterns for the statement, not on the model or the comparison |

### Variants Covered

| Covered | Not covered, so refused or outside the family |
|---|---|
| Largest and smallest; totals, counts, averages, distinct counts and values computed from them; ties broken by name or identifier; top N with a skip; ranks, positions, first and last values, lag and lead over groups; places, regions, parent records, the things the rows belong to; the pick as the answer itself or read by a later step through `exists`, a join or a value | A pick over groups whose shape is mixed is refused even where the question states a reading. A question that states its reading only through the size of the list, two names, a default for when nothing matches, or a sentence about another kind of thing is refused. A count of groups above a threshold and an average over groups are no pick: they keep the rules they had (`left_out` for an average) |

### Figures

All under `Path(model, CHOSEN, repair=True)`; before is `remains`, after is `groups`. Every admitted statement was checked against its reference on the populations of its set and on 200 edge populations built from them: groups without any matching record, amounts made negative everywhere or in part, amounts set to 0, a state or a year removed.

| Set | Questions | Before: correct, wrong, refused | After: correct, wrong, refused |
|---|---|---|---|
| G2 (5 `every`, 8 `matched`) | 13 | 13, 0, 0 | 13, 0, 0 |
| Other developer calculations with such a pick in any of their plans | 94 | 73, 3, 18 | 42, 0, 52 |
| G3, stated (`matched`, `every`) | 14 | 14, 0, 0 | 14, 0, 0 |
| G3, silent | 8 | 1, 4, 3 | 0, 0, 8 |
| Third bank (51 to 53) | 15 | 14, 1 (52/3), 0 | 13, 0, 2 (52/3, 53/3) |
| Fourth bank (54 to 56) | 15 | 14, 0, 1 | 14, 0, 1 |
| Fifth bank (57 to 59) | 15 | 14, 0, 1 | 14, 0, 1 |

The three wrong figures of the developer sets before are statements exact on the twelve populations of their set and wrong on the edge populations: I51b-2 (174 of 200: "the four dye houses" read as every house by the route and as the houses with a row by the reference), F2a-8 (177 of 200) and L52-2 (191 of 200). Of the 34 developer questions newly refused, those three were wrong; 31 were right figures whose questions state neither reading, among them 9 that name the list by its size only. The silent G3 question that gave a right figure before, G3-22, says what is answered when nothing matches, the only data on which its two readings differ; the rule refuses it. In the banks, 53/3 is of the same kind and was correct before. No repair turn was taken for the family; no new call was needed for the banks.

The wrong plans of `tests/span_draft_wrong_plans.json`: the rules refuse 39 of 103 (33 before); the route admits the same two as before (O-36, T-13).

### Cost

EUR 0.23: set G3 drafted and compared under `groups`, with three second looks under `remains`. All saved replies: EUR 34.16 under a cap of EUR 40.

### Limits

- The reader is a list of patterns and the builder of the route wrote it, set G3 and the questions of its tests. A question that states its reading in other words is refused; one that a pattern misreads as a statement admits the plan of that reading, and then only the comparison stands between it and a wrong figure.
- The rule refuses right figures: 31 of 94 developer calculations of the family, G3-22 and bank question 53/3, where the two readings differ only on data without any matching record and the question says what to answer then.
- Every figure is one draft; the edge populations are generated, not written by a reference author.

## Drafting Route: A Home Place Per Thing, And A Row Days After Another (request `near`; For Measurement Only)

The two blind comparisons on draft 43 lost five questions without a wrong figure. Replayed with fresh drafts: 60/2 (a Discarded bake one to three days after a Scorched bake of the same oven) drew a plan the language refuses, an `exists` on a shifted day the other step does not have; the repair turn found three shifted copies on this replay and was right on 301 of 301 populations. 62/2 (a Cleaned round 1 to 7 days after a Rained off round of the building) drew a count window over every round of the building, wrong on 251 of 301; the comparison refused it rightly. 62/1 (pairs of districts ordered alike on two figures) drew a plan wrong on 242 of 301, refused rightly: the language has no pair of rows of one step. 63/3 (a home arena per club by its largest total, ties left out) failed on a rule of the language: a first value inside a group had to name the group's own column in its order. 65/1 (a home studio per piano by its number of rows) drew a right plan, refused by the rule `pairs`: after the first position per piano one row per piano remains, and the rule did not see it.

The replay also found a hole in draft 43: a pick of a place inside each thing, grouped by the thing and the place, was taken for an order inside each group and was no pick. Set G4 shows it: G4-12, a home clinic by the largest total fee on a question that does not say whether a clinic without a test takes part, was a wrong figure under draft 43 (81 of 212 populations against the other reading).

```mermaid
flowchart TD
    G[Group over a thing and a place] --> W{Order inside each thing?}
    W -->|by the number of rows, first only| N[No pick of a place: a place without a row counts 0 and never comes first]
    W -->|anything else| P[Pick over the places inside each thing: the rule groups asks the question]
    G --> T{Can a thing have no row here?}
    T -->|yes| E[Which things take part is a pick of its own]
    T -->|no| F[No pick of things]
```

### What Changed

| Part | Change |
|---|---|
| Picks over several kinds of group | A value per group records the groups it is taken over for each kind, the thing and the place. An order or an extreme inside each thing is a pick over the places, and a pick over the things too wherever a thing can have no row (a parent record, rows that a filter removed). `Features.picks` gives one pick per kind, as before |
| The first by the number of rows | The first value, or a first position kept by a filter at 1 in the same step or as the first operation of the only step that reads it, inside each group in the descending order of a count of the rows of a group is no pick over the inner groups: every group that occurs has at least 1, one without a row 0 |
| A filter that 0 fails | A test that a value per group differs from 0 the way 0 fails (above 0, not 0, below a negative number) leaves the groups without a matching record out in both readings: no pick over them |
| Groups of one row | After a first position per thing kept at 1, each thing holds one row: an order inside it picks nothing, and the rule `pairs` sees one row per thing |
| First and last inside a group | The order names the columns that tell the rows of one group apart, not the group's own columns |
| `exists` with a day window | `["exists", S, [columns], [day, low, high]]`: step S has a row with the same values whose day lies from low to high days after this row's day, both included; a negative number counts days before |
| Reader | Three more ways to say that only things or places with a record take part: "for each work order with at least one operation", "a contract without visits has no home depot", "at each arena where it has at least one session" and "among the depots where" |
| Request `near` | `groups` word for word, except that a question that relates a row to another a number of days before or after it (`span_draft_prompt._DAY_WINDOW`) is drafted with the day window in the plan language. Every other draft, every repair turn of it and every comparison are those of `groups`, so their saved replies replay. `Path` defaults to `near` |
| Sets G4 and G5 | Twelve home-place questions and twelve day-window questions by the builder of the route, frozen with their digests before any draft |

### Figures

All under `Path(model, CHOSEN, repair=True)`. Before is draft 43 (`groups`, its code), after is draft 44 (`near`). Each admitted statement was checked against its reference on the populations of its set or bank and on 200 edge populations, as in draft 43.

| Set | Questions | Before: correct, wrong, refused | After: correct, wrong, refused |
|---|---|---|---|
| Banks seven, eight, nine | 45 | 41, 0, 4 | 41, 0, 4 |
| Bank ten (fresh drafts) | 15 | 12, 0, 3 | 13, 0, 2 |
| Bank eleven (fresh drafts) | 15 | 11, 0, 4 | 13, 0, 2 |
| G2 | 13 | 13, 0, 0 | 13, 0, 0 |
| G3 | 22 | 14, 0, 8 | 14, 0, 8 |
| G4, home places (new) | 12 | 9, 1 (G4-12), 2 | 10, 0, 2 |
| G5, day windows (new) | 12 | 0, 0, 12 | 12, 0, 0 |
| Developer calculations | 733 | 702, 10, 21 | 702, 10, 21 |
| Developer absent facts | 281 | 226 named, 1 calculated | 226 named, 1 calculated |
| Developer questions with a day window, drafted again under `near` | 19 | 18 exact, 1 named | 18 exact, 1 named |

The wrong-plan set: the route admits O-36 and T-13 under either draft; the rules refuse 38 of 103 (39 under draft 43: the wrong tie rule of P1-12 picks among networks kept by a count above 0, the same networks in both readings, and the comparison refuses it).

On the banks, 60/2, 62/2, 63/3 and 65/1 are correct after. 62/1 stays refused. 61/1, 63/0 and 63/1 are refused on these replays by the comparison: 61/1 and 63/1 plans are wrong (81 and 208 of 301), 63/0 is right and was refused on the first call and on the second look. The banks before and after differ in the drafts of ten and eleven, drawn afresh: the blind run gave 12 and 13.

A first wording of the day window in the request, "[day, -7, -1] is 1 to 7 days before this row, and the same day is not in it", made Y52-7 a wrong figure: "within 30 days after the request day" drafted as 1 to 29 days. That wording was dropped; the request gives one window before and one from the same day after, and Y52-7 is exact.

The developer calculations show the same outcomes before and after. Their 10 wrong figures and the one calculated absent fact are of the route as it was, found by the edge populations or by comparison replies the earlier tallies did not hold: I51b-2, F2a-8 and L52-2 (questions drafted under requests before `groups`, which do not run the rule), six averages and shares rounded over amounts the edge populations make negative (X53-11, P1-8, P4-6, P4-12, R1-16, U-20), V-5 (an average over the networks that logged any, taken over networks with any check of the year) and W51-20 (a missing fact calculated).

### Cost

EUR 1.53, by stage: fresh drafts of the five lost questions (EUR 0.09); sets G4 and G5 before and after (EUR 0.55); the five banks before and after with G4 again (EUR 0.31); G3, G4, G5 and the developer questions after, with the comparisons the developer tallies did not hold (EUR 0.05); the first wording of the day window on the developer questions and its rewording, with G5 and the banks drafted again (EUR 0.52). All saved replies: EUR 35.68 under a cap of EUR 40.

### Limits

- Pairs of groups (62/1) are not built: the language has no pair of rows of one step, and a construct for it needs its own set.
- The reader forms added here were written after G4 was drafted; G4 is no unseen test of them.
- The day window is described only to questions whose words relate rows by days; a question that does so in other words is drafted under `groups`.
- The developer measurement replays each question under the request it was drafted under; the 600 or so drafted before `remains` do not run the rule `groups`.

## Drafting Route: The Open Wrong Figures (request `safe`; For Measurement Only)

Draft 44 left seven wrong figures on the developer sets and one missing fact with a figure, all of the route as it was. This section closes the wrong figures with two rules of the platform and keeps the second look only where its first refusal cannot be about which groups take part. Nothing new is answered.

```mermaid
flowchart TD
    P[Compiled plan] --> S{An average or a count across groups?}
    S -->|yes| R1[Rule spread: the groups the question states, as for a pick]
    S -->|yes, first comparison refuses| N[No second look]
    P --> D{A rounding of a value that can be below 0?}
    D -->|the question says how a value below 0 is rounded| C[Comparison]
    D -->|it does not| X[Refused, no repair turn]
```

### The Faults

| Question | Cause | Case |
|---|---|---|
| V-5 | "Average Drift checks per network, counting the networks that logged any": the plan averages over the networks with any check of the year, those without a Drift check at 0, neither reading. The first comparison named exactly that; the second look said the same | The second look overturned a refusal that named a real difference |
| X53-11, U-20 | "Rounded down": the plan floors (-30.4 to -31), the reference cuts towards zero (-30) | The question is silent on a value below 0; both readings are defensible |
| P1-8, P4-6, P4-12 | "Halves rounded up": the reference adds 0.5 and cuts towards zero, so -11.6 gives -11 where the nearest whole number is -12; on an exact negative half the plan's half away from zero (-12) and "up" (-11) differ too | Silent on a value below 0; the reference is wrong on negative values that are no halves, and on negative halves two readings stand |
| R1-16 | A share of signed minutes: the reference answers 0 where the total is below 0, the plan divides by the negative total (5, 20) | Silent on a negative total; no reading of a share is sure |
| W51-20 | "Fixed treatments, run on weekends only": set W registers the weekend as a missing fact, but the release has the day of each treatment and the plan language its weekday | A disagreement between the registry and the catalog, not a figure the platform invents |
| I51b-2, F2a-8, L52-2 | Drafted under requests before `groups`, which do not run that rule | Drafted again under the present request: all three are refused by `groups` |

### What Changed

| Part | Change |
|---|---|
| `Features.spread` | Every average, count or distinct count taken across groups whose groups depend on the reading, as (shape, over, text) like `Features.picks`: an average of values per group, or a count of groups that a group without a record changes (a mixed set of groups, or a condition that 0 passes). Every listed place, region or parent record as it stands, and groups kept by a test that 0 fails, are no such choice |
| Rule `spread` | As `groups` for a pick: an average or a count across groups stands only where the question says which groups take part and the plan takes those |
| Second look | Not taken where the plan has an average or a count across groups: its first refusal stands |
| `Features.rounded` and rule `negative` | Every rounding (down, up, towards zero, to the nearest) of a value that can be below 0 is noted; the rule refuses it, with no repair turn, unless the question says how a value below 0 is rounded: a verb of rounding ("round", "truncate", or "cut" and "cuts" as whole words, so never "cutoff" or "cutting board") with a direction ("towards the lower number when negative", "towards zero") or a written negative example; "truncated to whole cents" alone says no direction. Counts, averages and shares of counts, the days from the earliest to the latest day of a group and the days from the row before in day order are never below 0 |
| Request `safe` | `near` word for word for every draft, repair turn and comparison; the route adds the rules `negative` and `spread` and the restriction of the second look (`span_draft_path.SAFE`). `Path` defaults to `safe` |
| Sets G6 and G7 | Eleven questions that average or count across groups and ten that round a signed average or share, by the builder of the route, frozen with their digests before any draft |

### The Second Look: Options

On the 763 right plans and the 140 wrong plans of the earlier drafts, and on every statement the route admits on the developer sets, G3 to G5 and the five banks:

| Option | Right plans recovered by the second look | Wrong plans or figures it admits |
|---|---|---|
| Keep it as it was | 8 of 763 (54/0 of the fourth bank among them); 4 on the route (F2a-9, F2c-1, R2-15, 54/0) | 0 of 140; 1 on the route (V-5) |
| Remove it | 0: those 8 and those 4 are refused, the fourth bank 13 | 0 |
| No second look where the plan averages or counts across groups (chosen) | All 8 and all 4: none of them averages or counts across groups | 0; V-5 is refused by its first comparison, and its plan by the rule `spread` |

### Figures

Before is draft 44 (`near`), after is `safe`. Every admitted statement was checked against its reference on its populations and on 200 edge populations.

| Set | Before: correct, wrong, refused | After: correct, wrong, refused |
|---|---|---|
| Banks seven to eleven (75) | 67, 0, 8 | 67, 0, 8 |
| G2 (13) | 13, 0, 0 | 13, 0, 0 |
| G3 (22) | 14, 0, 8 | 14, 0, 8 |
| G4 (12) | 10, 0, 2 | 10, 0, 2 |
| G5 (12) | 12, 0, 0 | 12, 0, 0 |
| G6, averages across groups (new, 11) | 8, 3, 0 | 8, 0, 3 |
| G7, signed roundings (new, 10) | 6, 3, 1 | 6, 0, 4 |
| Developer calculations, statements the route admits (709) | 703 right, 6 wrong | 690 right, 0 wrong: 13 right refused (7 by `negative`, 8 by `spread`, 2 of them by both), the 6 wrong refused by `negative` |
| Developer absent facts (281) | 226 named, 1 calculated | 226 named, 1 calculated (W51-20) |

The developer figures take each question under the request it was drafted under, with the rules of `safe` applied to its plan. Under the rule `groups` of the present request 35 more right statements of questions drafted before `groups` would be refused; it does not run under their own requests. The rules refuse 42 of the 103 wrong plans (38 before); the route admits the same two (O-36, T-13).

W51-20 keeps its figure: a rule against a weekday test would refuse 53 right statements of the developer sets and question 53/2 of the third bank. Whether a weekend is a fact of the release is for the registry to settle.

### Cost

EUR 0.25: the three older questions and V-5 drafted again, sets G6 and G7 before and after, and the banks under `safe`. All saved replies: EUR 35.94 under a cap of EUR 40.

### Limits

- The rule `negative` refuses right answers whose questions do not say how a negative value is rounded (seven on the developer sets), and the rule `spread` right averages across groups whose questions say which groups take part in words the reader does not know (eight, among them V-5 drafted again, a right plan now).
- Sign is read from the plan: a value that the question's own filters keep at 0 or above (days from a request to an operation on or after it) still counts as one that can be below 0.
- G6 and G7 were written by the builder of the rules.

## Drafting Route: Families Of Calculation (request `spans`; For Measurement Only)

The owner raised the development cap from EUR 40 to EUR 60 on 28 December 2026: `span_draft_model.CAP_EUR` is 60.0.

Six blind runs each found one or two calculations the typed plan could not state, and adding the one construct each run found did not raise the next score. This section takes stock by family of calculation, over the spent banks seven to twelve, the frozen sets and the questions a business asks, then builds the families that were missing and general.

### The Two Questions Lost On The Twelfth Bank

| Question | What refused it |
|---|---|
| 67/2, whole months from a join day to each session, a month without the day ending on its last day | The model replied "cannot" in its first call, on the original and on the repeat: the plan language had no number of months. Replayed, the same reply |
| 67/3, a running total per membership, then the sessions after the first that reaches the fee | Not the language: the plan states it with a running window sum, a position and a join. The blind draft is not kept; six drafts drawn again were all right (301 of 301), and on three of them the first comparison named a difference and the second look admitted the plan. The blind run used its three calls on such a refusal and a second look that refused too |

### Inventory

| Family | Example | Before | After |
|---|---|---|---|
| Days from one day to another, both ends or the gap | spans, waits | expressible | expressible |
| Weekday, year, month, day of the month, same month or year | weekends, 55/2 | expressible | expressible |
| Rows within a window of days of another row of the same thing | 60/2, 62/2 | expressible (draft 44) | expressible |
| Whole months or years between two days, with a month-end rule | 67/2 | not | expressible: `["months", d1, d2, RULE]`, years as months divided by 12 |
| Last day of a month; first day of a month | month ends | partly: the first day as `["add", d, 1 - day]` | expressible: `["month_end", d]` |
| A day some months after another | renewals | not | not |
| Every calendar day or month of a span, empty ones included | 58/2 | not | not |
| ISO weeks; quarters | | quarters through months; weeks not | the same |
| Running totals, previous and next row, gaps between consecutive rows, positions | 68/3, 51/2 | expressible | expressible |
| The first row that reaches a threshold, rows after or before a marked row | 67/3, 57/3 | expressible (a running window, a position, a group and a join) | expressible |
| Longest run or streak | 58/2 neighbours, M2-9 | expressible | expressible |
| Median or percentile | 63/0 | partly: positions and counts, ties stated | partly |
| Text of the free note: length, prefix, contains | | not, by design: the note is no column; only its verified condition reaches a plan | not, by design |
| Per thing, then per group; a home place per thing | 63/3, 65/1 | expressible (draft 44) | expressible |
| Things or days present in one group and absent from another | 66/2 | expressible: `exists` and its negation | expressible |
| Pairs of groups compared on one or two figures | 62/1 | not | expressible: `{"pairs": S}` |
| Rankings of the same groups compared | 58/1 | expressible | expressible |
| Every thing at every listed place, zeros included | G4-11 | not | not |
| Totals without the largest and the smallest row | 66/0 | expressible | expressible |

### What Changed

| Part | Change |
|---|---|
| `["months", d1, d2, RULE]` | The months from d1 to d2, undefined where d2 is before d1: `clamped` counts whole months, n months after d1 keeping its day of the month or the last day of a shorter month; `day` counts whole months reached only on the same day of the month (31 January to 28 February is 0); `calendar` counts from the month of d1 to the month of d2. Compiled from the year, month and day of each day and the length of a month, so the statement holds no month arithmetic of the engine. Never below 0 |
| `["month_end", d]` | The last day of the month of d |
| `{"pairs": S}` | A source: every pair of two different rows of an earlier step S, each pair once, ordered by S's key, with S's columns ending in _a and _b |
| Rule `months` | A number of whole months stands only where the question says how a month without the day of the month of d1 counts; a number of calendar months only where it speaks of calendar months. No repair turn on either |
| Rule `spread` | Pairs of groups are taken over the groups the question says take part, as an average across groups is |
| Reader | "a ... with no ... has 0", "having a total of 0", "all four ... take part" say that every group takes part |
| Request `spans` | `safe` word for word, except that a question that speaks of months (`_MONTH_WORDS`) is drafted with the two month constructs and one that speaks of pairs (`_PAIR_WORDS`) with the pairs source. `Path` defaults to `spans` |
| Sets G8 and G9 | Eleven questions on months and month ends and ten on pairs of groups, by the builder of the route, frozen with their digests before any draft |

### Figures

Before is draft 45 (`safe`), after is `spans`; every admitted statement checked on its populations and 200 edge populations. Banks ten to twelve were drafted afresh where their request changed.

| Set | Before: correct, wrong, refused | After: correct, wrong, refused |
|---|---|---|
| Banks seven to twelve (90) | 81, 0, 9 | 83, 0, 7 |
| Bank twelve alone | 14, 0, 1 (67/2) | 15, 0, 0 |
| G2 | 13, 0, 0 | 13, 0, 0 |
| G3 / G4 / G5 / G6 / G7 | 14/0/8, 10/0/2, 12/0/0, 8/0/3, 6/0/4 | the same |
| G8, months (new, 11) | 2, 2, 7 | 8, 0, 3 |
| G9, pairs (new, 10) | 0, 0, 10 | 8, 0, 2 |
| Developer questions whose request changed (12) | 10 right (M3-5 under its own earlier request), 1 not answered (F3-2), 1 named | 10 right (F3-2 among them), 1 refused by `groups` (M3-5), 1 named |
| Developer calculations, the rest | 690 right, 0 wrong under the rules of `safe` | unchanged: their drafts and plans are the same |

62/1 (pairs of districts) and 67/2 (whole months) are correct after. On G8 the earlier route gave two wrong figures: G8-8 and G8-9 ask for days at the end of a month, and the drafts tested the month of the next day, or nothing; after, with the month end described, both are right. G8-8 speaks of "the last day of their month": the first words that call for the month constructs did not include "their", and the first run under `spans` still gave the wrong figure; the words were widened before the second run. On G9 the first run refused three questions that say every group takes part ("has 0", "having a total of 0", "all four wings take part"); the reader was widened, and the figures above are those of the second run. The wrong-plan set: the rules refuse 42 of 103 and the route admits the same two (O-36, T-13).

### Left Out

- A day some months after another, and every day or month of a span: each needs a construct that makes rows or days the data does not hold; the month rule of the first and the month list of the second are open choices a question rarely states.
- Text of the note: by design the note is no column, and its verified condition is the only thing of it a plan reads.
- Every thing at every listed place: the cross of two lists needs its own rule on which pairs take part.

### Cost

EUR 0.85, by stage: fresh drafts of 67/2 and 67/3 with six more drafts of 67/3 outside the saved replies (EUR 0.07); the first runs of G8 and G9 before and after (EUR 0.41); their second runs and the banks before and after (EUR 0.23); sets G3 to G7 and the developer questions whose request changed (EUR 0.14). All saved replies: EUR 36.79 under a cap of EUR 60.

### Limits

- The months rule reads words; a question that states its month-end rule in other words is refused.
- On the generated populations the clamped and same-day rules almost never differ (0 of 200 edge populations on the three silent G8 questions): the rule refuses on words, not on a difference the populations show.
- The reader forms and the month words were widened after the first runs of G8 and G9, which are then no unseen test of them.
- The comparison still refuses right plans of ordered calculations (67/3 on three of six drafts before the second look).

## Drafting Route: The Words That Differ (request `looks`; For Measurement Only)

The comparison call refused right plans. This section measures how often, sorts the false differences, and changes the route only where a class can be checked by the platform. `looks` is the default request; every earlier request replays, and the draft, the repair turn and the comparison of `looks` are those of `spans` word for word, so every saved draft and first verdict is reused.

### Measured First

Every right plan the route had: the 763 right and 140 wrong plans of the earlier corpus (developer sets and spent banks), banks seven to twelve with the saved draft and two drafts drawn per calculation (216 drafts), and sets G2 to G10 with the saved draft and more drafts drawn (238 drafts). Drawn drafts are not saved replies.

| Plans | Reach the comparison | False difference | Second look admits |
|---|---|---|---|
| Corpus, right | 705 | 16 (2.3%) | 8 |
| Banks seven to twelve, right | 197 | 3 (1.5%) | 1 |
| Sets G2 to G10, right | 200 | 0 | none needed |

The second look column counts three samples per plan of each second look, drawn outside the saved replies, for the 16 of the corpus; for the 3 of the banks it is the saved second look.

| Class | Plan shape | Plans | Second look |
|---|---|---|---|
| A tie rule the question does not state | ordered step, position | F2c-1, F2c-9, Q-20 | admits F2c-1, F2c-9; Q-20 refused (the question names the operation number) |
| The 0 of a number of days where the later day comes first | ordered step (lag), day span | T-17, T-23, O-31, O2-17 | refused in 12 of 12 samples of the second look of `spans` |
| What a step's rows are (same-day rows, a collapsed one-row total) | ordered step, nested aggregate | O-20, O-26, 54/0 | admits mostly |
| A sign, records or rows, a default for an empty month | aggregate | F2a-9, F2a-7, D81-3 | admits all three |
| The step a filter or a lag reads, the gap of a pair | ordered step, nested aggregate | S2-9, O2-14, 59/3 | admits S2-9, O2-14; 59/3 refused |
| A lower median position | position | 63/0 | refused |
| The form of the answer | ordered step | T-19 | refused |

The one class the second look never recovers is the 0 of a day count: the plan language counts days with both end days as 0 where the second day comes first, and the comparison reads that as a difference from the question. The tie rule is the second: the language requires a further column in every order.

### What Changed

```mermaid
flowchart LR
    D[Draft] --> R{Platform rules}
    R -- refused --> X[Refused]
    R -- pass --> C{Comparison}
    C -- same --> A[Admitted]
    C -- differs --> L{Second look: same, or the words that differ}
    L -- same --> A
    L -- words --> W{Platform: the words stand in the rendering and are a convention the question does not address}
    W -- yes --> A
    W -- no --> X
```

- The second look of `looks` asks for `{"same": false, "clause": "...", "difference": "..."}`: the words of the calculation that differ, copied exactly. `span_draft_cover.convention` admits the plan only where those words are written in the rendering as they are and are one of two conventions: a tie rule by a further column ("then treatment_id ascending") where the question speaks of no tie, no equal values and no lowest or highest identifier or number; or "0 when the second day is before the first", with or without "both included", where the question speaks of no day before another, no earlier day and nothing negative. Any other words, words not in the rendering, or no words keep the refusal. The model still decides nothing the platform checks itself, and still writes no SQL.
- The rule `backward` (under `looks`): a number of days from the day of the row after a day to that day, or from a day to the day of the row before it, in the order of that day, is never above 0 and is refused where the question speaks of no day before another. The plan says so itself: `Features.backward`. It refuses O-36 and O-21 of the wrong-plan set and the wrong F2c-12 of the corpus; no right plan of the corpus, the banks or the sets has such days. It also makes the 0 convention safe: a backward span is refused before any comparison.
- An average across, or the number of all, the listed places or regions of a step that carries a value per each of them is a choice of groups for the rule `spread`: their number is the divisor. A draft of set G6 averaged the wings as the sum of their counts over the number of wings and was admitted. A count of those that meet a condition, and a value per parent record, are no such divisor (two right plans, G2-11 and 64/1, showed it during the change; both are tests).
- `MAX_CALLS` stays 3.

### Wrong Plans Admitted

| Plans | Before (`spans`) | After (`looks`) |
|---|---|---|
| Wrong-plan set, 103 | rules refuse 42; admitted O-36, T-13 | rules refuse 45; admitted T-13 |
| Corpus wrong plans, 140 | admitted 2 (O-36, T-13) | admitted 1 (T-13) |
| Banks seven to twelve, 216 drafts | 0 | 0 |
| Sets G2 to G10, 238 drafts | 2 (a drawn G3-12, a drawn G6-3) | 1 (the drawn G3-12) |

The second look of `looks` on the saved replies admitted one wrong plan, O-21, whose days ran from the later check to the earlier one; on the first version of `looks` without `backward` the wrong-plan set admitted three. Sampled three times each, the second look of `spans` admitted 3 of 246 samples of wrong plans and that of `looks` 0 of 246: the rise came from one draw. The rule `backward` now refuses O-21 before the comparison.

### Figures

| Plans | Before (`spans`) | After (`looks`) |
|---|---|---|
| Corpus, right, 763 | 697 admitted (8 by the second look), 8 refused by the comparison, 58 by the rules | 703 admitted (14 by the second look), 2 refused by the comparison, 58 by the rules |
| Banks seven to twelve, right drafts | 195 admitted, 2 refused by the comparison, 8 by the rules | the same |
| Sets G2 to G10, right drafts | 190 admitted, 10 refused by the rules | the same |
| G10, 36 drafts | 32 right admitted, 3 right refused by the rule `negative` (G10-2), 1 wrong refused by `groups` | the same |
| Developer questions, 1014 (298 under the new request, the others under the request each was drafted under) | 707 right, 0 wrong, 25 refused, 1 vacuous; of 281 without data behind them 226 named, 53 under another name, 1 calculated, 1 not answered | the same, question by question |

False differences that stand after the second look: corpus 8 of 705 before, 2 after (Q-20, T-19); banks 2 of 197 in both (63/0, 59/3); sets 0 in both.

### Tuned After A First Run

- The floor convention first read only "0 when the second day is before the first"; the second looks quoted it with "both included" before it, and the reader was widened after the first run on the corpus. The corpus is then no unseen test of it.
- `backward` was added after the first run on the wrong-plan set showed O-21 admitted.
- A change to the rule on groups kept by a test their zero fails was tried and withdrawn: it refused right plans whose question states the test (F51b-4, H51a-4, 63/1).
- The rule on listed groups was narrowed twice after the runs showed G2-11 and 64/1 refused.
- G10 was written and frozen before any change; its drafts were drawn before the change too.

### Cost

EUR 4.69: the saved replies rose from EUR 36.79 to EUR 37.65 (comparisons and second looks), and EUR 3.83 went to drafts and second looks drawn outside the saved replies: bank drafts EUR 1.24, set drafts EUR 1.05, samples of the two second looks EUR 1.54. Cap EUR 60.

### Limits

- Both conventions read words of the question. A question that speaks of a tie or of an earlier day in other words is no longer exempt; one that uses "before" for a period ("checks before March") makes the rule `backward` and the floor convention silent.
- The second look still decides "the same" on its own: a wrong plan whose difference it misses is admitted as before. The samples show that rate low, not zero.
- The comparison still refuses two right corpus plans and two right bank plans; T-19 is a difference of answer form and Q-20 one of a tie rule the question names.
- The rule `negative` refuses G10-2, a right plan whose count plus 1 is never below 0.

## Drafting Route: Days Some Years On And Every Year Of A Range (request `periods`; For Measurement Only)

`periods` is the default request. It is `looks` word for word, except that a question that speaks of a day some years or months after another (an anniversary, "two years after", "18 months later") is drafted with the shifted day, and one that speaks of the years of a written range ("each year from 2019 to 2026") with the listed years. A question with neither is drafted and compared exactly as under `looks`, so its saved draft and verdicts replay.

### Why The Ninth Blind Bank Lost Three

| Question | Step that refused | Cause |
|---|---|---|
| 70/1, the rank of one named parish among four | The rule `groups`, before any comparison | The reader of which groups take part read "the number of parishes with a strictly higher total" as "only the parishes with a matching record", and the question also says every parish takes part: "both", so no figure. A value compared ("with a higher total") names no record; the reader now says so |
| 70/2, rows in each tenancy's second year | The model, in its first call: "cannot" | The plan language had no day some years after another |
| 71/3, the year with the largest total, then a count in it | The comparison and its second look, rightly | The plan picked among the years that have a Damaged scan; a year without one, at 0, could win. The plan was wrong on 2 of 101 populations. The language had no list of years |

### What The Language Holds

```mermaid
flowchart LR
    Q[Question] --> C{Cue words}
    C -- a day some years or months on --> S["shift: d, n, years or months, clamped or next"]
    C -- the years of a written range --> Y["source: years Y1 to Y2"]
    S --> R1{Rule shifted}
    Y --> R2{Rule years}
    R1 -- the question says where a missing day goes, and the plan takes it there --> K[Comparison]
    R2 -- no pick among the years with rows where every year takes part --> K
```

- `["shift", d, n, unit, rule]`: the day n years or months after d, n any whole number, negative for before. Where the month reached lacks the day of the month of d, `clamped` takes the last day of that month (29 February plus one year is 28 February, 31 January plus one month the last day of February) and `next` the first day of the next month (1 March). It is an expression of a day, so it bounds the rows of each thing by a day of that thing, in a filter, a calculation or a comparison.
- `{"years": [Y1, Y2]}`: one row per year from Y1 to Y2, both included, at most 100, with the column `year`, also a year without any row; a step grouped by a column named `year` joins to it.
- The rule `shifted`: a shifted day stands only where the question says where a missing day goes (1 March or the first day of the next month; 28 February, the last day of the month or a shorter month) and the plan takes it there. A question that says neither, or both, gives no figure and goes back to no repair turn.
- The rule `years`: a pick (`top`) among the groups of the year of a day, the years that occur among the rows, is refused where the question has every year take part ("a year with no ... has a total of 0", "every one of the eight years", "each of these years"). A count of the years that meet a condition is no pick: a year without rows fails it in both readings.

### Figures

| Measure | Before (`looks`) | After (`periods`) |
|---|---|---|
| Banks seven to twelve, 90 | 83 right, 0 wrong | 83 right, 0 wrong |
| Bank thirteen, 15 (drafts drawn again; the blind replies are not kept) | 12 right, 0 wrong (70/1, 70/2, 71/3 refused) | 15 right, 0 wrong |
| Sets G8, G9, G10, saved drafts | 27 right admitted, 3 right refused by rules, 2 wrong refused by rules, 1 named | the same |
| Set G11, saved drafts, 12 | 2 right; 4 "cannot", 3 wrong refused by the comparison, 3 refused by rules | 11 right admitted, 1 right refused by the comparison (G11-9) |
| Set G11, 36 drafts with 2 drawn per question | | 33 right admitted, 3 right refused by the comparison (G11-9, all three), 0 wrong |
| Wrong-plan set, 103 | rules refuse 45; T-13 admitted | the same |
| Corpus of earlier plans, 903 | 703 right admitted, 2 right refused by the comparison, T-13 admitted | the same |

The comparison refuses G11-9 on every draft: the question opens with "for each patient" and the comparison reads a count per patient. The question asks one total; the wording is the set's own.

### Tuned After A First Run

- G11 was written and frozen after the language and the rules were built, before any of its questions was drafted; it is no unseen test of the cue words, which were written for the blind bank's questions.
- The rule `years` was added after the first replay of 71/3 showed the comparison alone refusing the pick among the years with rows.

### Cost

EUR 0.71: the saved replies rose from EUR 37.65 to EUR 38.15 (bank thirteen drafted again before and after, set G11 before and after, the sets and the corpus), and EUR 0.21 went to the drafts of G11 drawn outside the saved replies. Cap EUR 60.

### Limits

- The cue words decide when the language describes a shifted day or the listed years: a question that speaks of them in other words is drafted without them and is refused by the model or by the comparison.
- Every month of a range, or every day, is still no source: 58/2 asks for every month between two days and the model replies "cannot".
- The rule `years` sees only `top`; a largest or smallest value taken over the years with rows is left to the comparison.
- The reader of which groups take part still reads words; "with a higher total" now names no record, other phrases of a compared value may still be read as one.

## Drafting Route: The Plan Algebra (request `algebra`)

The model fills a plan that names no query language; a compiler per target writes the query. The route of the trial (`span_draft_path`: its module functions, and every `Path` built without a request, which is how the blind harness builds it) drafts under `algebra`. `periods`, the last request of the route's own plan language, and every earlier request are chosen by name and replay from the saved replies.

```mermaid
flowchart LR
    Q[Question] --> M[Model fills an algebra plan]
    M --> T[span_algebra: typing and validation]
    T --> F[span_algebra_features: facts the rules read]
    F --> R[span_draft_cover: rules on the question's words]
    R --> C[Comparison and second look on span_algebra_text]
    C --> K{Capabilities of the target}
    K -- an identifier is missing --> X[Refusal with the target's text]
    K -- all present --> S[span_algebra_sql: Trino statement]
    T -- fails --> X
    R -- refuses --> X
    C -- refuses --> X
```

### Modules

| Module | What it holds |
|---|---|
| `span_algebra` | The plan schema, its typing, the candidate keys of every step, and the one generated list of 109 capability identifiers (`op:`, `fn:`, `agg:`, `src:`) |
| `span_algebra_eval` | The row evaluator in Python: the meaning of every operation and function |
| `span_algebra_sql` | The compiler, with a Trino dialect and a SQLite dialect; a strict statement where an undefined condition decides an `if` |
| `span_algebra_backend` | The three targets (Trino, SQLite, the evaluator), each with the identifiers it declares, and the refusal of a plan that uses one a target lacks |
| `span_algebra_lower` | The route's own plan written in the algebra, with the same figure |
| `span_algebra_proof` | The proof by figures of that writing: `python -m trial.span_algebra_proof [--banks HARNESS] [--shard K N] [--out FILE]` |
| `span_algebra_text` | The plain wording of a plan for the comparison |
| `span_algebra_features` | The facts of a plan the rules read, from the algebra's operations |
| `span_algebra_route` | A plan of the algebra as the route reads it, in the shape of the route's own (`Compiled`), and the text fields a plan may read |
| `span_algebra_prompt` | The text of the request |

"Trino" in the trial is the mechanical adaptation of the Trino statement to SQLite (`span_staged_eval._adapt`), as for every Trino statement of the trial; the blind run grades on a real Trino server, so the list of periods between two days of a step (a table of the numbers 0 to 9999) and the text functions meet a real server there for the first time. `test_span_algebra` states both statements as text.

### The Rules On The Algebra

The rules of `span_draft_cover` read the same question words as before, on facts taken from the algebra's operations:

- **membership** (`groups`, `spread`, `years`): every order, take, first or last value, rank, position, smallest or largest value across the rows of a step whose rows are places, regions or the things the rows belong to, and every average or count across them, with how those members are fixed: by a list (a list source, the parents, a cross of lists), by the data (a group of rows), the two at once (`mixed`), or the same in both readings (`all`). A condition inside an aggregate gives every member a value. Each aggregate has the value it gives on no row (0 for a count or a sum, undefined for the others), and so has every value derived from such values: a filter or a count by a test is read on a member without any row by that value. A test it fails keeps the same members in both readings; a test it passes keeps it, so the members depend on the reading. A count of the rows that meet a test is read as a filter by that test and a count. A value made 0 where it is undefined, at any depth of an expression, is there for every listed member. Picks that give the same figure in both readings are taken back: the largest of a value never below 0 read as the answer with 0 for no row, the first member in the descending order of such a value whose value is the answer, and inside each member the first position by a count of its rows where only that position is kept. A pick of the members with the largest count of their rows (the first in the descending order of an unconditioned count, one row taken, or the rows whose count equals the largest) is taken back where `span_algebra_absent` proves the answer the same in both readings: where the grouping holds a row, a member without one has a count of 0 and is never picked; where it holds none, the answer must not depend on the pick, so each step is read again knowing only that no row passes the grouping's filters, and the answer's step must come out the same in both readings (a step whose filters include the grouping's has no row in either; a match with a step without a row keeps none). `test_span_algebra_absent` checks every proven plan against the plan of the other reading, written out, on generated populations (no row, no matching row, one member only, ties at the top, costs below 0), and every neighbour the proof does not cover (a value of rows the grouping does not count, a pick by a sum, two members taken) is refused and differs on some population.
- **repeated, pairs, one_row, ends, backward, months, shifted, negative, direction, number, dated, invented, negation**: on parent values summed over rows, counts of rows grouped by a thing and a place, counts of a step that keeps one row, `days_between` (gap) and `count_days` (both end days), 1 added to a number of months (both end months), lag and lead origins, `months_between` and `add_months` rules, roundings of values that can be below 0, and the literals of the plan.
- A count over rows grouped by a thing and a place is a double count only where the count keeps neither: per place it is the number of its things.
- 1 added to `days_between` is a validation error, as in the route's own language.
- 1 January and 31 December of a year the question names, written as days anywhere in a plan, are that year for the rule `dated` (in both languages).
- A shift by `add_months` gives the rule `shifted` no fact where the shifted day is the first day of a month (`period_start` by month, quarter or year, or a written first day), or where a whole number of years is read only through `year` or `period_start` by year: no month-end rule changes such a figure.
- The validation of an inner or left join on a step that is not unique on its columns names the cross of a step with itself, for pairs of rows that share a value. The words reach the model in the repair turn only.

The readers of the question's words, shared with the route:

- A list of answer codes ("answer 1 for Pulley, 2 for Piston", "Pulley = 1") is no statement of who takes part: the values it codes are not read as named.
- What the question says of one without a matching record decides over the list it names: five zones named one by one and "a zone with no visit does not count" read as only those with a record. Two of the listed values named, or the list named by its number, say neither reading.
- "That never had" is one of the words for "without".
- A list named by its number and its noun ("our four service regions") names each of its values, for the rule `invented`.

### Measures

All figures of the column "After" are of one version of the rules and the wording.

| Measure | Before (`periods`, draft 48) | After (`algebra`) |
|---|---|---|
| Banks seven to fourteen, 120 positions | 109 right, 0 wrong | 115 right, 0 wrong |
| Sets G2 to G11, saved drafts, 135 positions | 101 right admitted, 0 wrong admitted | 98 right admitted, 0 wrong admitted |
| Developer sample of 300 questions (the request each was drafted under before) | 210 right, 0 wrong, 63 of 83 missing facts named | 196 right, 1 wrong (M3-10), 67 named |
| Wrong-plan set, 103 lowered | 1 admitted (T-13) | 1 admitted (T-13): rules refuse 46, the comparison 56 |
| Its right plans, 103 lowered | | not measured: the comparisons of the final wording are not drawn |
| Mutation wrong-plan set, 346 mutants of right algebra plans | | 0 admitted: rules refuse 13, the comparison 333 |

On equal rules (the present rules of the route applied to every saved reply of "Before", with its repair turn and its comparison under `periods`):

| Measure | Before (`periods`, present rules) | After (`algebra`) |
|---|---|---|
| Sets G2 to G11 | 101 right, 0 wrong admitted | 98 right, 0 wrong admitted |
| Developer sample of 300 questions | 193 right, 0 wrong admitted; 8 questions open (6 repair turns and 2 comparisons not saved) | 196 right, 1 wrong admitted (M3-10) |

The table above it: "Before" applies to each question the rules of the request its reply was drafted under; several of those requests had no rule `groups` or `negative`. Of the 16 right figures of the sample that "Before" admits and "After" does not, 11 are refused by the rules `groups` (5) and `negative` (6), which refuse the route's own plan for the same question as well; 2 by the rules where the route's plan has no such fact (I53b-2: a list kept to the two values the question names, and Q-19: a count of the listed networks whose latest Passed check is undefined or earlier, which a network with no check meets); 2 by the comparison (P1-7, F52a-2); 1 is the wrong figure M3-10. "After" admits 2 that "Before" does not. In the sets, G4-5 and G5-5 are drafts that are wrong or invalid after the repair turn, G11-7 is a plan that leaves out a year with no record, which the question counts, and G4-2 is refused by the rule `groups` on a question that names neither reading.

The lowering gives the route's figure on every population: 2,252 saved plans on 29,608 population runs, all four figures equal (route, Trino, SQLite, evaluator).

### The Admission Screen

Every native statement of the comparison passes the admission screen of the drafting route before any read: `trial.span_draft_admission.screen`, the shared screen of `trial.shape_policy` and `ontaix_engine.validation`, which also admits a match of a column with the same column of its table against a step grouped on it (a join on all the step's group columns, or an `EXISTS`). The comparison's harness admits at least as much, but for a set operation that compares a column with itself. The Trino target includes that read policy: it writes each construct in a form the screen admits with the same meaning, or it refuses the plan by capability (`PolicyRefused`, read by the route as "the target cannot evaluate ..."). No statement the screen refuses leaves the target: `span_algebra_backend.trino_statement` screens what it writes and names a refusal by the joins and crosses of the plan.

The statement ends in one aggregate over its answer step, `SELECT COALESCE(SUM(t.c_x), EMPTY) AS answer FROM s_step AS t`: the step holds at most one row (the plan does not check otherwise, and the evaluator raises where a step holds more), so the sum is its value, and no row or an undefined value gives the plan's empty value.

| Construct | Trino target |
|---|---|
| A join along the release's approved relationship, or to a step grouped on the columns it matches | a join, or `EXISTS` / `NOT EXISTS` / `CASE WHEN EXISTS` |
| A join on K to a grouping by K of the same source, read back through the steps between (rows kept and values added before the grouping; groups kept, values added and the first groups of one order after it), from a step that has only kept rows and added values; a key both steps derive by the same expression counts as a column of the source, and further pairs may match values of the group | the values of each row's group: count, sum, average, smallest, largest, any and all over the window `PARTITION BY K`, counting the rows the grouping keeps; the group exists where it has such a row and a defined K; the first groups of the order by their dense rank among the kept groups; a further pair as an equality on the row |
| A join on a key of a source to a choice of that source's rows (rows kept by filters and by joins of these kinds, the first rows of one order), from a step read from the same source | a flag on every row of the source: kept, and its position among the kept rows in that order within the count; the chosen row's values |
| Joins of these kinds inside the steps the other step reads before its grouping or choice | flags on the same rows, read by the outer flag |
| A left join from a list, periods or computed columns to a step unique on its columns | one lookup per added column, `(SELECT j.c FROM s_other AS j WHERE ...)` |
| A cross with a step of the data, kept by a test and grouped on a key of the other member | one row per row of that member with a match: each aggregate as the same aggregate over the matching rows of the data, `(SELECT ... FROM data AS j WHERE test)`, kept where one exists |
| A cross with a member that holds one row per value of a written list (the list, or a step read from it and unique on its column), at most 64 values | the other member's rows once for each value: the value written, the member's other columns looked up on it |
| Periods between two days of a step, or more than 366 written periods | a sequence of days, `UNNEST(SEQUENCE(first, last, INTERVAL ...))`, at most 10,000 periods; SQLite generates the same days recursively |
| A join to a step of one row on no columns | one value per added column, `(SELECT j.c FROM s_other AS j)` |
| A cross of written lists and periods | the written list of their pairs |
| Distinct rows | a grouping on all their columns |
| A match with a step that is not grouped on the matched columns | refused by the screen, named by the plan's joins |
| Where the plain forms are refused: a step that only keeps rows of a cross, read by one step only as its source | read as part of that step, so the forms of a cross below apply to the two together |
| Where the plain forms are refused: a cross of two steps of the data kept by a test and grouped on no column, with counts, sums, smallest or largest values | for each row of one member, each aggregate over the rows of the other member that pass the test with it (`(SELECT ... FROM other AS j WHERE test)`); the group's value is the count or sum of those, or their smallest or largest |
| Where the plain forms are refused: a cross of a step with itself kept by equal columns K on both sides, conditions on one side and comparisons of the place columns of the two sides, grouped on those place columns with a count, at most 64 combinations of places | for each written combination of permitted places, the sum over K of the rows of one side at the one place times the rows of the other side at the other (`GROUP BY K`); a group where that sum is above 0 |
| Where the plain forms are refused: the operations on each row (kept rows, added values, joins written as a join, a lookup or `EXISTS`) over a cross with a member of written rows | written once for each written row, each branch with the written value in it, then the branches together (`UNION ALL`); groupings, windows and orders over the branches together |
| Any other cross with a step of the data | refused, `src:cross` |
| A semi or anti join on columns K, each matched to itself, from a step of the same source to one that keeps rows and adds values, with a condition that bounds the other row's day from this row's day by written numbers of days (a comparison of the two days, each plus a written number, or of the days between them; a value either step derives as its day plus a number counts as that day), parts on one row alone that read only columns neither step derives, and a test that the rows differ on the column that names a row of the source read (the row's own key; on the parents, the thing's key) | the count, over the window `PARTITION BY K ORDER BY` the day as a number of days `RANGE BETWEEN` the bounds, of the rows the other step keeps, less this row where the rows must differ and the span holds the same day; SQLite reads the same frame over the number of days from `julianday`; a row with an undefined day or K matches nothing |
| A semi, anti or mark join with any other condition on other rows | refused by the screen, named by the plan's joins |
| A join with no pair along the approved relationship whose keys both steps derive alike from the same source, to a step of distinct rows | the window form of a join to a grouping, distinct rows read as a grouping with no value |
| The rows two steps share or do not share (`intersect`, `except`) | refused, `op:set.<kind>` |
| A plan that reads no table of the release | refused, "a plan without a table" |
| A comparison, in one row, of a column of the rows with a column of their parent | refused by the screen, "the read policy" |

SQLite writes the same forms and writes the joins, crosses and lists of periods the Trino target refuses. The proof compares the Trino statement the target gives wherever it gives one and counts each refusal by capability. `test_span_algebra_screen` holds one plan per form and per refusal and runs the target over the saved algebra plans of the developer sets and of sets G2 to G11, against the row evaluator on the populations of each question.

### What The Release Needs

- The free-text fields a plan may read are a property of the release. In the trial the release description permits the note where it already exposes it to a marker test; the product needs this as a release property.
- Other names for the rows of a release: a question that calls a row a visit where the release calls it a repair is read by the comparison as another thing (74/1). The release needs to say what else its rows and things are called.

### Limits

- A number of rows to take that comes from the data is said by a position and a comparison; the model replied "cannot" on 74/3. A sentence of the request would say it, and every draft of the request would be drawn again.
- A condition stated in the wording, with its field, its value and its bound, that the comparison accepts stays a wrong figure. M3-10 is a known admitted wrong plan under both languages: the question defines a drift-prone station (2 or more Drift checks) and asks for the largest Drift count of any station; the plan keeps only the stations with at least 2 before it takes the largest count, so it answers 0 where the largest count is 1 (1 of the question's 12 populations). The comparison accepts a filter the question does not ask for: under `algebra` it replies the same, and under the route's own language the draft of the request `own` makes the same filter and the route admits it. The error repeats across drafts, so a second draft that has to agree does not remove it.
- The facts of the route's own plans come from its compiler walk (`span_draft_plan`), those of an algebra plan from `span_algebra_features`. On the route's 828 saved plans lowered into the algebra, the rules give the same verdict on the route's facts and on the algebra's for 821.

### Accepted Smells

- `read(..., compiler=...)` in `span_draft_path`: the compiler of a request is a parameter of the reading.
- `same(..., naming)` in `span_draft_prompt`: the request decides whether the note of a release is a fact of the comparison.
- `TargetRefused` is a `PlanError`: a target's refusal is read as a plan the route cannot use.
- `Source` and `Op` are each one dataclass with optional fields by kind.
