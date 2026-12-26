# Multistage analytics: the stage path (wave 0 trial T-001)

Status: trial only. Nothing here is wired into a product path, the shared policy,
frozen sources or benchmarks. Entry point: `trial/stage_path.py`.

## Why

The compose review path offers a checked choice only when fixed templates
understand every word of a sentence. A question that combines several stages
(a qualified population, a different reported condition, a parent amount, a
subtraction, a ranking) defeats every template at once. The stage path reads
each part independently from local cues and lets the released compiler
verify the combination.

## Pipeline

```
question + release
  │  stage_ground   operands, numbers, side clauses       (raises on doubt)
  │  stage_graph    clause/operand graph → stage specs    (raises on doubt)
  │  stage_compiler lower → compile → consistency → unit → screen → assess
  │  stage_path     1..6 verified readings → one model choice or skip
  ▼
typed plan → widened(typed, r) → shared assess        (no model-written SQL)
```

1. **Grounding** (`stage_ground.ground`). The existing linker maps release
   vocabulary to tokens (`@event`, `@entity`, `@sN`, `@aN`, `@rN`, `@cents`,
   `@units`, `@budget`, ...). Operands are released values only. Each integer
   needs exactly one comparator from the wording. Whole side clauses that only
   restate released semantics are removed from the core tokens, so they never
   become filters: a leading or trailing context clause ("for our review"),
   zero on empty input ("return 0 if none"), parents with no visible children
   ("including those with no operations"), kept ties, and kept signs.
2. **Clause/operand graph** (`stage_graph.specs`). Local parts, each found on its own:
   - *Measure head*: one counting cue ("how many", "number of", "count") or one
     additive cue ("total", "sum", "net", "how much", "add up") and its noun.
   - *Anchor*: the one entity followed by a relative or verb ("that", "whose",
     "with", "had", ...). Its clause, up to punctuation, qualifies entities.
   - *Test groups* in that clause, split at "and"/"but" and at a new verb after
     a noun. Each group yields one stage: a count threshold, a collective
     total, distinct days or places, existence, non-existence ("no", "without",
     "never", "did not have"), or a comparison of two counts ("more A than B").
   - *Runs*: values of one kind joined by "or" form a membership test; joined
     by "and" they pool reported events, or inside a test group make one test
     per value ("both a Completed and a Cancelled operation").
   - *Ranking*: first/last with its noun, only within an entity named as its
     owner ("their first", "each batch's last", "whose earliest"). A global
     first day, or "overall", is refused. Values inside the noun phrase filter
     before ranking, values attached after it filter the ranked rows. Ties are
     always kept (calendar day, never an ID).
   - *Whole-entity absence*: "lots without any movement at X" opens the
     entity's qualifying clause, so it becomes a zero count per entity (all
     rows of a qualifying entity stay reportable), never a row filter.
   - *Distinct counts*: "at least 2 movements in different places" counts
     distinct places (or days). A "different" that no stage consumes refuses.
   - *One described event*: with "a/an/single" before the event noun, every
     value of the group tests that one event ("a movement totalling over 100
     cents", "a movement with a negative cost and more than 10 units"). A
     conjunct with no noun, count or negation of its own continues the same
     event, never a separate existence test.
   - *Subtraction*: "minus"/"less" splits the measure into two signed sides, or
     subtracts each parent's own amount.
   - *Position* of every remaining value: before the head it restricts every
     row; after the head in the head clause it restricts the reported rows; in
     a trailing clause it is either, when tests exist.
   - *Coverage*: every token must be consumed by a part, be a closed neutral
     word, a linked noun, or a word of a released field name. Anything else
     (an unreleased fact, "average", "only", "per", a period) raises.
3. **Stage spec** (`stage_graph.Spec`), the new IR: `measure`, `row` (every
   row), `focus` (reported rows only), `tests` (per-entity collective
   conditions), `rank` (pre, post), `minus` or `minus_budget`, `parent`
   (region and amount conditions), `include_empty`.
4. **Lowering** (`stage_compiler.lower`), a pure function of spec and release,
   emitting only operations the released compiler already accepts:
   - Related release, no ranking and no distinct day/place: parent grain.
     `before` = row filter, `rollup` = one aggregate per test and per reported
     measure (zero for parents without matching detail), `steps` = parent and
     test filter, then a derived difference. A parent amount is summed once
     per qualifying parent.
   - Otherwise detail grain: group by entity with test and measure aggregates,
     filter, sum; or a window by entity when distinct days or places of
     qualifying entities are reported; or the ranking window. Without tests a
     single filter and the final scalar.
   - The compiler wraps the final scalar so empty input is zero.
5. **Verification** (`stage_compiler._verify`), in order, each failure named
   in the audit: compile and explanation (`frame_cardinality.prepare`),
   `widened(typed, r)`, the shared consistency check (`relation_path._consistent`:
   every named value and field used, the coverage dependency check), the
   reported unit (`intent_legacy.output`), the request reader's measure
   (`relation_terms.requested`), the shared scalar `screen`, and the shared
   `assess` admission. Identical plans are merged.
6. **Review wire** (`stage_path`). Options are the compiler explanations keyed
   by `compose_review._identity(question, release, typed)` (16 hex digits),
   sorted by identity, in the compose review body (8400 byte bound before the
   grammar seal). The model replies `{"choice": id}` or `{"skip": true}`.
   `decide` re-derives the readings, never trusts the reply beyond the
   identity, and admits `widened(typed, r)` through `assess`.

## API (same contract as `compose_review`)

- `request(question, release) -> dict` one request body: messages and response schema.
- `decide(question, response, release) -> Decision`.
- `program(question, response, release) -> dict | None`: `mode="stage"`,
  `typed`, `report`, `roles`, `explanation`, `sql` for an admitted choice.
- `route(question, release) -> "outside" | "refused" | "stage" | "prior"`.
- `stage_path._violates(question, typed, release)`: the obligation audit of one
  typed plan (deterministic, no model, no data).
- `audit(question, release) -> dict`: deterministic audit. Route, grounded
  tokens, graph verdict, and for each reading its spec, verdict
  (`offered`, `duplicate`, `rejected at <stage>`), typed plan and explanation.
- `stage_compiler.readings(question, release)` and `stage_compiler.lower(spec, release)`
  for review of the translation itself.

## Front door (applies to every path, earlier ones included)

1. **Hazards, refused before any path** (`stage_path._hazard`,
   `stage_ground.context_hazard`): a place outside the release keeps the earlier
   refusal. An owner-led clause ("for our ...", "in this ...", "during this
   ...") is dropped only when every word of it is a closed purpose word
   (`stage_ground.INERT`: "for our audit", "as part of this review"); anything
   else ("for our priority customers", "for this quarter", "in our factories
   with ISO certification") is refused. So is a relative period ("this week",
   "last month") and a tie used as a condition ("movements with ties").
   Keeping ties ("keeping ties", "ties included") is not a hazard, and nor is
   leaving them out ("leave out ties", "excluding ties") beside a strict
   comparison (more, higher, greater, ...), which only restates strictness.
   A place outside the release raises in `request` as before. Any other
   hazard gets a skip-only request under the same one-call conditions: the
   same release details and original question, the grammar
   `{"oneOf": [{"skip": true}]}`, and no options. `route` is `"refused"`.
   `decide` returns `blocked` without an attempt only for the explicit
   `{"skip": true}` on the one content channel. Any other reply is
   `invalid` or `incomplete`, with attempted-calculation detection kept, and
   is never admitted. It earns no gap credit. `program` is `None`.
2. **Obligations of the wording** (`stage_path._violates`), checked on the exact
   typed plan of every admitted decision, whether it came from an earlier path
   (`decide` re-reads `compose_review.program`) or from the stage path:
   - a ranking cue without an entity owner may not rank only within
     entities. An owner is adjacent ("their", "its", "whose", "each X's") or
     opens the sentence ("For each X, ... the first later day ..."). A cue
     followed by "overall" never has one. A calendar date predicate ("first
     day of the month", "last calendar day of a week") is not a ranking. A
     plan that computes a global earliest or latest day (a min or max of day
     not keyed by entity) satisfies an unowned cue, even beside a per-entity
     ranking;
   - an amount written for one described event ("a movement totaling over
     100 cents") may not bound a per-entity sum (group, window or rollup). Only
     the single-row test is admitted;
   - "X without any / with no / that did not have ..." after an entity may not
     become a row filter: the plan must group or roll up by entity and may not
     negate before it;
   - "different / distinct / unique / separate" places, days or entities
     require a distinct count of that field.

   A violating earlier decision becomes `blocked`. A plan that cannot be
   audited (the question cannot be linked) is never treated as safe.

## Precedence (earlier reviewed paths are preserved)

`stage_path` delegates to `compose_review` when an earlier path owns the
question and its plan meets the obligations: a checked frame plan; an earlier
interpretation; any compose composition that assembles; or a compose search
that is too large. When the earlier frame plan or every compose composition
breaks an obligation, the stage path may answer instead.

A missing name from the frame gap reader keeps the gap unless the stage path
has a verified reading **and** every word of every name is released vocabulary,
a neutral word or a released field-name word. Such a name is not an exact
missing dependency. A name with any unreleased word keeps the gap.

The stage path also delegates when it finds no verified reading, more than six,
or a body over the byte bound.

## Invariants

- One model call at most, with a closed grammar: one identity or skip. No
  model-written SQL, no rows, no model calculation. No reply field outside the
  one content channel is read (`single_channel`, the smuggling and metadata
  checks of the compose review path).
- Every offered plan was compiled, screened and admitted before it was
  offered. `decide` repeats admission on the chosen plan.
- An identity binds question, release and typed plan. A stale identity, or
  one for a changed question or release, is invalid.
- Grounding values come only from the release. A place outside it is refused
  before any reading.
- Explanations are compiler output. Nothing in the prompt is model text.
- No disjunction across kinds; no NOT over a conjunction; two separate values
  of one kind on one side are refused; an "or" that is not a value
  coordination is refused.
- A test that admits zero (count = 0, at most N) is lowered only where every
  entity in scope is enumerated: always at parent grain, and at detail grain
  only without a row filter and with a predicate.
- Determinism: same inputs, same readings, same order, same identities.

## Limits (fail closed, by design)

- One anchored entity, one measure head, one ranking cue, one subtraction.
- No averages, rates, percentages, medians, per-group lists, top-N, periods,
  date literals, calendar weeks or months, consecutive-day runs, notes or
  opening dates. These stay with the earlier readers or fail.
- No universal tests ("only", "all their treatments were"), no "per", no
  ranking combined with entity tests, no tie breaker.
- A related release with a row filter but no tests reports parents having at
  least one such detail. An event release cannot count entities without
  visible rows.
- Lexical: unknown open-class words refuse, even when harmless. Coverage is
  widened only by the closed neutral list and released field-name words.
- A reading that the shared screen or admission does not accept is dropped,
  even if the plan is right.

## Extension path

- New stage: add a field to `Spec`, recognize its cue as a local part in
  `stage_graph`, lower it in `stage_compiler` to existing compiler operations,
  add a regression with real bindings. The verification chain is unchanged.
- New compiler operation: add it to the trial compiler extension
  (`clause_program`, `frame_cardinality`) first, with its own explanation
  text and screen coverage; only then emit it from lowering.
- DAX or another backend: a future backend would consume the same typed plan
  (or `Spec`) through its own verified compiler and admission, chosen by the
  release. Nothing in this trial emits or claims DAX support; the only
  executable target today is the Trino dialect via `widened`.
- Arbitrary similar releases: all vocabulary is taken from the checked
  release (field names, states, permitted areas and zones). No question,
  domain, value or case ID is encoded.

## Reachability

On the earlier hard numeric cases the stage path offered 0 of 12 verified
calculations, and 7 of 12 on the basic diagnostic. The causes this follow-up
addresses are:
- an earlier frame plan or compose composition that breaks an obligation no
  longer shadows the stage path;
- an earlier missing name made entirely of released or neutral words no
  longer shadows a verified stage reading.

No guard was loosened for reach. These rules are general and use no case
text. Any change in reach is to be measured on the independent comparison.

## Risks

- The 4B model may pick the wrong reading when two are offered (for example
  where a trailing location applies). Readings differ only by compiler
  explanation; the explicit skip remains.
- A neutral word can still carry meaning in rare phrasing ("over"). The
  coverage list is closed and reviewable.
- `assess` replays the shared derived report; a correct plan it rejects is
  not offered.
