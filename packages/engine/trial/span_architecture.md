# Multistage analytics: span composition (wave 0 trial T-001)

Status: research trial only, opt-in. Entry point: `trial/span_path.py`. Nothing
here is wired into a product path, the shared policy, sources or benchmarks. No
earlier file was changed except the wording of unmeasured claims in
`synth_architecture.md`. None of the code or tests in this document were run while
it was written. They must be run before any claim is made.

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
   - All pass, and the choice shares a plan with the span frame (or the frame
     reads nothing): the earlier wire is kept unchanged (`earlier`).
   - Otherwise the request offers the guard-clean earlier options plus the
     frame's verified, guarded options, at most six (`guarded`). Only frame
     options remain when none is safe (`span`), and only the skip when nothing
     is left (`refused`). An earlier set that shares no plan with the complete
     clause reading is not taken as exact. Its safe options stay visible, because
     equivalent plans can differ in structure (a kept place versus the same
     place on both sides of a comparison).
   - The bounded builder's guarded options (`synth_build.build`, full
     `synth_check` chain) are added beside the frame's, so a correct reading of
     wording the frame does not read stays reachable.
   - A kept earlier option is decided and described exactly as its own wire
     decides and describes it.
3. One checked frame plan on the compose wire: the span request when it
   composes; otherwise the earlier wire.
4. `program`, `abstain`, `open`: the span request when it composes. Otherwise an
   abstain lists every possible missing fact (`span_gaps`, always a superset of
   the earlier names), and any other wire stays.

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
| `contradiction` | any | leave some row possible. A field must not equal two values, and integer bounds must leave a value (not "cents < 0 and cents > 100"). This holds in one conjunction, in successive row filters before a regrouping, and between those filters and each conditional aggregate (`count_if`, `if`) of a later group, window or parent rollup, which would be forced to zero. A filter after a window is not applied to it. "Or", "!=" and comparisons of two fields never conflict. |
| `comparison` | a comparison cue with no number after it: "than", "exceed…", "above", "over", "beyond", "below", "under", "outnumber…" | compare two computed measures (or a measure and the parent amount); a co-occurrence or a filter is refused |
| `difference` | "how many/much more/fewer/less … than" | subtract two computed measures; a test is refused |
| `daily` | entities and one calendar day ("on the same day", "on any one day", "per day", …) | group by entity and day together somewhere, never by day without entity, and report distinct entities when entities are counted |
| `unreadable` | — | be a readable typed plan for a readable question |

The `daily` and `comparison` rules close the two classes QA reported on the
synthesis path. The checker accepted a day-only grouping because a daily phrase
asked only for "day" in the grouping. A free "exceeded" or "count of A … count of
B" was bound to no operator, so a co-occurrence passed, and so did a filter
equating one status to two values.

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
- it is a purpose framing.

No run is called context. This covers facts written apart from any released
noun, such as equipment a job requires or a date an adjective implies after a
temporal cue. Earlier names are always kept, and the model may only name one
listed run or skip.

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
distinct plans are offered; otherwise nothing is offered. Every candidate keeps its named verdict for audit.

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
  options and the body size.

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
    it, and every offered plan is guard-clean;
  - unsafe inherited options are never offered or admitted;
  - a reused written-program wire blocks an unsafe admitted plan;
  - safe built options stay offered and decide as before;
  - safe earlier wires are byte-identical;
  - missing facts and calculations;
  - hazards, grammar, attempts, stale identities, side channels, audit and parent
    grain.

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
- zero qualifying rows of a parent population, lowered at parent grain.

## Boundaries

Not read by the frame, so the earlier wire is kept:

- ranking, first/last, temporal order, calendar days, kept ties;
- calendar windows and date literals;
- averages, ratios, rates and percentages;
- top-N and lists;
- grouping by area or day;
- distinct-count heads;
- a place between the entity and its clause ("batches at Amber with …");
- a region inside a row condition;
- "and" between two values of one kind;
- "whose …" clauses;
- disjunctions of conditions;
- more than one subtraction;
- an unread word anywhere.

The long-term list (first/last and calendar windows, grouped comparison of
mutually different criteria across groups other than the entity) needs new frame
roles. Calendar windows also need a compiler form that the shared consistency
check accepts.

## Risks

- **Not run.** No test or claim here has been executed. The frame's token
  assumptions (for example that "checks" links to the event noun and "at least 2"
  is one bound span) come from reading the grounding code. They may be wrong; if
  so, a family fails closed and its test fails.
- **Earlier exactness is checked, not proven.** An earlier choice is kept
  unchanged only when it is guard-clean and shares a plan with the frame. The
  guards are general obligations, not a proof of meaning: an earlier option that
  breaks none of them but misreads the question stays offered beside the
  frame's reading.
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
