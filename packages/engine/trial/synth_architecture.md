# Multistage analytics: the synthesis path (wave 0 trial T-001)

Status: research trial only. Nothing here is wired into a product path, the shared
policy, the frozen stage path (c7294c4), sources or benchmarks. Entry point:
`trial/synth_path.py`. No existing file was changed.

## Why

On the twelve hard numeric requests from before this study, the stage path offered
no verified calculation at all (0 of 12). On the basic diagnostic it offered 7 of
12, and all seven were right on 32 populations. So the bottleneck is coverage, not
correctness. Each earlier path needs a complete hand parser to understand every
word before it can offer anything. This path removes that requirement only for
structure: one constrained model reply writes a small typed program over meanings
that were grounded deterministically. Everything the reply could get wrong in a
way we can check is checked, and anything else fails closed.

## What earlier raw program generation got wrong, and what changes here

`portable_path` form 3 and `analytics/program_planner` asked the model for the full
compiler IR as nested JSON. Reading that code shows these weaknesses:

| Earlier weakness | Here |
|---|---|
| Nested JSON with compiler internals (step kinds, `v0..v9`, grain, rollup, `if`/`count_if` trees). A 4B model breaks the nesting, and a JSON grammar for the full IR is large. | One string field, at most 240 characters, over a closed character set (`^[a-z0-9 ;,()<>=!+-]+$`). The grammar is two branches: `{"plan": string}` or `{"skip": true}`. Parsing is deterministic code. |
| The model writes literals: state codes, place names, integers. A value can be invented, or a number can be copied with the wrong comparator. | The language has no literals. Values are `pN` and integers are `nN`, numbered from the grounded question. Each `nN` keeps the comparator written in the question, so the model chooses only what it bounds. |
| Nothing binds a number to the quantity it bounds. | Each number carries a unit read from the wording (rows, entities, areas, days, units, cents, budget). It may only bound a quantity of that unit. |
| The model chooses grain, joins, rollups and zero handling, so a parent amount can repeat once per detail row. | Lowering chooses grain. Parent amounts are summed once per parent. Zero-admitting tests are lowered only where the population is enumerated. |
| A plan that compiled was a plan that matched; coverage used one missing-dependency hint. | Cue ⇄ operator obligations, unit binding to the head, all meanings used, then the existing shared consistency check, output unit, screen, the stage path's wording obligations, and admission. |
| Two attempts with repair hints. | One call, no repair, an explicit skip. Any failure is `invalid`, never a number. |
| A long system prompt that explains the compiler. | About 2 KB of stage verbs, closed forms and four domain-free examples. |

## Pipeline

```
question + release
  │  stage_path.route            hazards, outside, stage readings: unchanged
  │  synth_path._prior           can an earlier path still offer a checked plan?   → prior
  │  synth_ground.ground         pN values, nN bounds with unit, side clauses, closed vocabulary
  │  synth_ground.head           the asked unit (no numeric head → prior)
  │  request                     one body ≤ 8400 bytes: details, meanings, fields, question
  ▼  model: {"plan": "..."} or {"skip": true}
  │  synth_check.verify          syntax → meanings → unit → wording → lower → compile
  │                              → consistency → output → screen → obligation → admission
  ▼
typed plan → widened(typed, r) → shared assess                (no model SQL, no data)
```

### When it routes (`route == "synth"`)

The stage route must be `"prior"`, and **no earlier path can still propose a checked
answer**:

- no stage review;
- no frame candidate, or only one that breaks a stage obligation (it would be
  blocked anyway);
- no compose combination that assembles without breaking an obligation; a compose
  search that is too large counts as an earlier path;
- no earlier missing-fact name with a word outside the closed vocabulary (such a
  name keeps the gap);
- the question grounds, names a numeric head, and the body fits 8400 bytes.

Any exception counts as an earlier path. Hazards (`refused`) and places outside the
release (`outside`) follow the stage path exactly. In every other case `request`,
`decide` and `program` return what `stage_path` returns, byte for byte.

## Grounding (`synth_ground`)

- The same normalization and side-clause removal as `stage_ground`: purpose
  clauses, zero on empty, "including those with no …", kept ties, kept signs. One
  more phrase is consumed: one calendar day ("on the same day", "on any 1 day"),
  recorded as `daily` (compose_mentions `_daily`).
- `pN`: each distinct released value (status, area, region, verified flag,
  weekday), numbered in reading order.
- `nN`: each integer with exactly one comparator from the wording (stage
  `_numbers`). Its unit is the noun after it, an amount before it, or "N X in
  different places/days" for areas or days. A number without a unit raises.
- Vocabulary: every unconsumed word must be in the stage path's neutral list,
  released field-name words, the closed operator-cue sets (first/last, negation,
  only/all, or, distinct, most/fewest, comparison, subtraction, after/before,
  each/every/per), or a small closed function-word list. Any other word may be an
  unreleased fact, and the question is not offered. Notes and opening dates stay
  unsupported, as in the stage path.

The prompt shows the meanings as `p1: diagnosis code is Drift` and `n1: >= 2 (rows)`,
and the fields as `units: reading count`, `cents: adjustment cents`, …

## The program language (`synth_program`)

```
keep R;  rank first|last [overall] [R];  keep R;  group K[+K];  qualify T and T;  report V
R  pN | nN(units|cents) | day CMP first(R)|last(R) | not X | (X) | X and Y | X or Y
M  rows | rows(R) | sum(units|cents[,R]) | distinct(day|area|entity[,R])
T  any(R) | none(R) | all(R) | nN(M) | nN(budget) | M CMP M | M CMP budget | [not] pN (parent region)
V  groups | budget | M | M-M | M-budget | max(M) | min(M)
```

Stage order is fixed, `report` comes last, there are at most 3 `keep` stages,
nesting is at most 4 levels deep, each level has one joiner, and the canonical
rendering is a fixed point. Its meanings:

- conditional measures: `rows(R)`, `sum(cents,R)`, `distinct(area,R)`;
- qualification: `group` and `qualify`;
- ranking with ties kept: `rank`;
- temporal predicates: `day>first(R)` per entity, weekdays, `group day`,
  `distinct(day)`;
- comparisons: `M>M`, and against the parent amount, `M>budget`;
- subtraction: `M-M` and `M-budget`;
- peaks over groups: `max` and `min`;
- the parent measure: `budget`, once per parent.

## Checks (`synth_check.verify`, each named in the verdict)

1. **syntax**: the closed language only.
2. **meanings**: every `pN` is used, every `nN` exactly once, and each bounds a
   quantity of its own unit.
3. **unit**: the reported unit must be the unit of the first head cue ("how many X",
   "number of X", "total/sum/how much X"). It must also agree with the shared
   `relation_terms.requested` when that names one.
4. **wording**: closed cues and operators must imply each other.
   - first/last: a rank or day comparison in the same direction, with the owner
     the stage path's `_owned` requires (per entity, or `overall`);
   - negation ⇔ `not`, `none`, `!=`; "only" ⇒ `all`, and `all` needs a universal cue;
   - "or" ⇒ `or`; `or` needs "or" or two pooled values of one kind;
   - "different" ⇒ `distinct`;
   - most/fewest ⇔ `max`/`min`;
   - a free "than" ⇒ a comparison; a comparison needs a comparative cue;
   - "minus"/"difference" ⇒ subtraction, and subtraction needs a cue;
   - after/before ⇔ day comparisons;
   - "same" ⇒ a group or day equality; one calendar day ⇒ `group day`;
   - each/every/per + key ⇒ grouping or ranking on that key;
   - every group key is named, and a group is consumed by `qualify`, `groups`,
     `max` or `min` (a per-group list is never summed into one number);
   - kept ties ⇒ ranking; kept signs ⇒ a sum;
   - units, cents and budget only where the wording names them.
5. **lower**: `synth_lower.lower`, a pure function of program, meanings and release.
   - Related release, `group entity`, no rank → parent grain: rollups are zero for
     empty parents, a region-only `keep` becomes a parent condition, the budget is
     summed once per parent. A `keep` before a parent count with no test asks for
     at least one kept row, as in the stage path.
   - Otherwise detail rows. A test that admits zero (`none`, "at most", `>=`
     between counts) is lowered only on an event release, with no earlier filter
     or ranking and with a row predicate. A related release never lowers it at
     detail grain.
   - A window output is never referenced inside the same window. Parent terms
     raise outside parent grain.
6. **compile**: `frame_cardinality.prepare` (its explanation) and `widened`.
7. **consistency**: `relation_path._consistent` (every named value and field used,
   missing-dependency check).
8. **output**: `intent_legacy.output` is `None` or the reported unit.
9. **screen**: the shared scalar screen.
10. **obligation**: `stage_path._violates` on the exact plan: unowned ranking,
    one described event versus a total, whole-entity absence as a row filter,
    distinct places or days.
11. **admission**: `portable_admission.assess`. `decide` repeats it on the
    admitted plan.

## API (same contract as `stage_path`)

- `request(question, release) -> dict`: `messages` and `response_schema`.
- `decide(question, response, release) -> Decision`: `sql`, `blocked` (only the
  explicit skip, not attempted), `invalid` or `incomplete` (side channel, metadata,
  a `plan`/`choice`/`compose`/`skip` key outside the content).
- `program(question, response, release) -> dict | None`: `mode="synth"`, `typed`,
  `report`, `roles` (`program` canonical text, `meanings`, `binding`),
  `explanation`, `sql`.
- `route(question, release)`: `"outside" | "refused" | "stage" | "prior" | "synth"`.
- `audit(question, release)`: route, hazard, grounded tokens, meanings, head unit,
  side-clause flags, body bytes.

## How QA validates a program and its binding

- `synth_path.check(question, program_text, release)` runs the full chain without
  a model. It returns `verdict` (`admitted`, `rejected at <stage>`, `ungrounded`)
  and the route. An admitted program also returns `typed`, `explanation`, `sql`
  and `roles`, exactly as `program()` returns them for that reply.
- `roles["binding"] = compose_review._identity(question, release, typed)`
  (16 hex digits), also available as `synth_path.binding(...)`. It binds question,
  release and exact typed plan. A changed question or release changes the
  meanings, so a stale program fails at `meanings` or later.
- `roles["program"]` is the canonical program. `synth_program.render(parse(x))`
  normalizes spacing; equal canonical text on the same grounding gives the same
  plan.
- To check an admitted plan's semantics independently: `prepare(typed, r).explanation`
  is the compiler's own step description, and the plan executes through the same
  `widened` path as every earlier arm.

## Development examples and tests

`trial/synth_examples.py` holds 13 invented questions over the three fixture
bindings, each with a program and a typed plan written from the wording, plus 13
named rejections. Five examples are questions the stage path also reads. For these,
the synthesized plan must equal a stage-verified reading, which checks the lowering
independently.

Tests:

- `tests/test_synth_program.py`: the language and its rejections.
- `tests/test_synth_check.py`: plans, cross-checks, named failures, lowering rules,
  grounding refusals.
- `tests/test_synth_path.py`: route, request bounds, one-call grammar, decide and
  program, skip, invalid and side-channel replies, stale replies, preservation of
  every earlier path, hazards, audit.

None of these were run in authoring. They must be run before any claim.

## Coverage (bounded by design)

The path can express these, without a sentence-specific reader:

- conditional measures, qualification by counts, sums, distinct days or places, or
  comparisons;
- existence, absence and universal tests;
- parent amounts and parent regions;
- subtraction, including the measure minus the parent amount;
- ranking within each entity or overall, with ties kept;
- temporal order relative to each entity's first or last matching day, weekdays;
- grouping by day, area or entity, with peaks (max/min) over groups;
- valid empty behaviour: COALESCE to zero, and empty parents enumerated.

Out of scope, so the question is skipped or not routed:

- averages, rates, ratios, percentages, medians;
- top-N, lists, per-group outputs;
- date literals, calendar weeks or months, consecutive-day runs;
- notes and opening dates;
- elapsed days;
- disjunctions of group tests;
- NOT over a conjunction.

The other bound is lexical: any open-class word outside the closed lists stops the
route.

## Risks

- **Model choice is not proven by the checks.** The checks remove whole classes of
  wrong readings: dropped values, dropped cues, wrong units, invented numbers, fan-out
  and empty-population errors. They cannot prove that a well-formed program matches
  the meaning. Example: `keep R` (a row filter) versus `qualify any(R)` (an entity
  filter) when the wording is loose. The reviewer still sees the compiler
  explanation of the admitted plan.
- **Shadowing is avoided, not a gap.** Synthesis is offered only where nothing
  checked was. A frame path without a candidate could still let the model name a
  missing fact. Under synthesis, such a question becomes a skip (`blocked`). The
  closed vocabulary limits this to wording made only of released and closed words.
- **Cue lists are closed and reviewable.** A neutral or cue word can still carry an
  unexpected meaning in rare phrasing ("over", "left", "when").
- **`max`/`min` units.** The shared output check reports `None` for peaks, so unit
  binding rests on the head check alone.
- **`min` at parent grain.** It includes parents without rows (value 0), matching
  "every permitted parent" in the prompt.
- **Budgets are not measured here.** The task text is about 2 KB; the body bound
  is enforced at runtime (over 8400 bytes keeps the earlier path) and asserted for
  the routed examples. The reply is at most 240 characters, well below 512 output
  tokens. Whether the local server's grammar support honours `pattern` is not
  verified. `maxLength` and deterministic parsing hold either way.
- **The shared request reader.** `relation_terms.requested` may disagree with the
  head on unusual heads; that fails closed at `unit`.

## Revision 2: bound comparisons, strict anchors, bounded morphology

QA found three classes of wrong programs that the actual `decide` admitted. Each
is now closed by a general rule in `synth_check._wording`.

- **Qualitative comparisons** (`_comparisons`). The single free "than" and the
  nearest comparative word before it in the same clause form one "A than B"
  structure. "more, greater, higher, larger" mean `>`; "fewer, less, lower,
  smaller" mean `<`.
  - The program's `M CMP M` must have exactly that strict direction. The mirrored
    `B < A` is the same test; `>=`, `<=`, `=` and `!=` are refused.
  - A value written in the A phrase belongs to the A measure only. A value in B's
    noun phrase (up to its first noun) belongs to B only. Any other value, such as
    a trailing place, applies to both sides or neither; one side only is
    ambiguous and refused.
  - Both measures must have the unit the wording names for the comparison: an
    amount if one is written, distinct places or days with "different", rows
    otherwise. "Higher total dye cost" therefore never compares cents with row
    counts.
  - At most one comparison and one structure; a "than" without a comparative
    word refuses.
  - A comparison with the parent amount compares cents only. Its direction must
    be the one direction the wording gives: "than", "exceed/above/over/beyond"
    for `>`, "below/under" for `<`.
- **Temporal order** (`_temporal`). "after, later, following, subsequent" mean
  `>`; "before, earlier, prior, preceding" mean `<`. Only "on or after" and
  "on or before" are inclusive, and their "or" is not an alternative.
  "since" and "until" are refused.
  - One day comparison per cue, at most one.
  - The anchor of `first(R)`/`last(R)` is the phrase after the cue. It must
    contain the matching first/last word, and R must name exactly the values up
    to its event noun. A value after that noun is ambiguous and refused.
  - An anchor value may be used outside the anchor only if the wording also names
    it outside. "Bleached treatments after … first had a Fixed treatment" can
    therefore never become `rows(p2 and day>first(p1))`.

Coverage, without any list of past questions:

- **Harmless variants** (`synth_ground.known`). A regular plural of a released
  field-name noun, or a plural, past or progressive form of a closed neutral word
  or verb, is accepted.
  - Any form sharing a stem with a released value, the note, the verified
    condition or an operator cue is refused. It could be an unlinked condition
    ("drifting" for the state Drift, "followed" for the cue "following").
  - Roots shorter than three letters never reduce to function words ("thing",
    "seed").
  - Verbal inflections of field-name nouns are not accepted, since a verb can
    state an unreleased fact.
  - A few closed connectives ("if", "whether", "however", "some", …) are added;
    none can carry a condition.
- **Counted zero.** A bare 0 or "zero" before the event noun is an equality
  (`= 0`, unit rows). Any other number without a comparator still raises.
- **Negative boundaries and signs.** Examples prove "below -100 cents" and
  "a negative adjustment" ground, admit and lower as row filters on cents.

Examples: `synth_examples.ADMITTED` (now 20), `EQUIVALENT` (mirrored or
symmetric forms that must be admitted), and `REJECTED` (now 28, including every
wrong form QA reported, each rejected at `wording`).

## Revision 3: a bounded builder before any written program

The local model's written programs failed syntax: it used unsupported nouns and
fields, extra stages and free text. So on the synthesis route the model is now
asked to write a program only when nothing better is possible. `_synth` chooses
one of three requests, always one call:

| kind | when | grammar |
|---|---|---|
| `options` | `synth_build.build` admits 1–6 distinct plans | the compose review wire: `{"choice": id}` or `{"skip": true}`; id = `compose_review._identity(question, release, typed)` |
| `program` | grounded, numeric head, no bounded set | the program grammar of revision 1 |
| `abstain` | unread wording, no earlier named missing fact | `{"missing": one of the unread qualifying spans}` or `{"skip": true}` |

### The builder (`synth_build`)

The builder derives candidate programs only from grounded meanings and closed
cues:

- **Runs:** values of one kind joined by or/and/comma. A negation or "only"
  directly before a run (across bridge words) fixes its polarity.
- **Numbers:** a number attaches to the runs inside its own noun phrase and is
  placed by its unit.
  - A count, distinct days, places or entities, or a parent amount become group
    tests.
  - An amount becomes a group total, one described row (`any(X and nN(f))`), a
    row filter, or a condition of the reported rows.
- **Shapes**, each gated by its cue:
  - flat rows, with a signed difference by operand order when "minus/difference"
    is written;
  - one group grain: entity, day (one calendar day, or "each/per day"), area,
    or entity and day;
  - a ranking with its owner;
  - a temporal anchor;
  - "A than B" or "A outnumbered B".
- **Run roles:** each run that no number claims takes one role: a row filter,
  the reported rows only, or a group test (`any`, `none`, `all`, the parent
  region).

Bounds:

- `MAX_UNITS` = 4: free runs plus numbers.
- `MAX_GENERATED` = 256 texts; above that, nothing is offered.
- Only the pure checks (`synth_check.precheck`) run on every text.
- `MAX_CHECKED` = 12 may reach lowering and compilation; more means nothing is
  offered.
- `MAX_SHOWN` = 6 distinct admitted plans.

Every option is the full `verify` result, and `decide` reruns the stage
obligations and admission on the chosen plan.

Audit:

- `synth_path.audit(...)["options"]` maps each identity to its canonical program.
- `["builder"]` lists every candidate with its verdict.
- `program()` returns `roles.source` = `built` or `written`.
- `synth_path.kind(question, release)` names the request.

### Wording covered, without stored questions

- **Counted zero:** a bare 0 before any counted noun (rows, places, days).
- **Signed magnitude:** a sign merged with the one number of the same amount in
  its phrase. "negative … more than N" is `< -N`; "at least N" is `<= -N`. An
  upper bound on a negative magnitude is a range and refuses.
- **Definitions:** one clause "T means/is defined as …" whose term is unread
  vocabulary and whose body is only released values and row amounts with their
  comparators. Each later use of T becomes one value (`kind="defined"`). An
  unused term or an unread body refuses.
- **Same day as:** "on the same day as" is one calendar day.
- **Verb comparisons:** "A outnumbered B" is bound like "more A than B".
- **Context and missing facts:**
  - An unread run next to a counted noun, a value or a number may be a missing
    fact.
  - A run with an operation word (average, rate, share, …) is an unsupported
    calculation, and any other run is context.
  - Context and operations are never offered as missing facts, so the
    abstaining model can only skip.

### Limits of this revision

- No date literals: the linker rejects them and the expression language has no
  date literal.
- No calendar months or weeks: `month_end` fails the shared consistency compile.
- No "since" or "until".
- No averages or ratios.
- No two comparisons, two temporal cues or two definitions.
- The builder offers nothing with more than four free runs and numbers, no
  subtraction inside a grouping, and ranking only without grouping.
- Equivalent readings (a row filter versus a group existence test for the same
  count) can appear as separate options, because plans are merged only when
  identical.
- The abstain request replaces the earlier free-text missing request only when no
  earlier missing name exists. Where the frame path names one, that path is kept.

## Revision 4: scope of anchors, exact counts, operand-local modifiers

QA found three wrong admissions. Each is closed in both the checker (so a
written program fails too) and the builder.

- **Anchor numbers** (`_temporal`, `_anchored`). A number written after the
  temporal cue, within its clause, bounds the anchor rows only. That is
  `first(p2 and n1(cents))` for "first had a Tinted treatment costing more than
  5200 cents". A number written anywhere else never appears inside the anchor.
- **Exact single counts** (`_ones`). Only "just / only / exactly (a) single |
  one" before a counted noun is an equality to one. A bare "single" or "once"
  is no longer neutral vocabulary, so it never grounds.
  - "count(ing) each X once" is removed as a restatement of a distinct count, and
    the reported unit must be X (`Grounded.dedup`).
  - In the abstain request a quantity word is its own span, never a missing
    fact. A real fact beside it is still offered, so named missing facts are not
    lost.
- **Operand-local modifiers** (`_comparisons`, `_compared`). In "more A at X
  than B at Y", a value after B's noun of a kind A also has belongs to B only.
  - A side's own values may not be used anywhere else (keep, other tests,
    report).
  - Other trailing values still apply to both sides or neither.

Coverage, from the same closed rules and no question text:

- **Noun reading** (`noun_after`) crosses values, measure adjectives and up to
  three closed neutral words ("zero recorded Cancelled operations"). It stops at
  connectives, cues and punctuation.
- **Per-row amounts:** "100 cents each", "each cost more than 100 cents",
  "… per treatment" mark the bound `each`. It must be used as a row filter
  (`nN(cents)`), never as a total.
- **Signed comparisons:** "more negative than -100" is `< -100` (the magnitude
  for a positive number); "less negative than" (a range) refuses. A signed bound
  may restate "in magnitude" or "in absolute terms/value".
- **Definitions** also as "T is B" and "B are called T". A term used alone
  stands for its rows ("how many redos").

## Revision 5: missing facts versus unsupported calculations, empty counts in scope

**Named dependencies** (`unknown_spans`). An unread run is a missing fact when
it reaches a counted noun, a released value or a number in its clause. It may do
so across up to four closed connector words: articles, quantity words, negations
and non-cue neutral words. Examples: "with a warranty", "were organic",
"without a permit".

A run is an unsupported calculation, never a fact, when:

- it contains an operation word; or
- it heads a released amount, either right after it ("dye cost variance") or
  with the amount as its "of" complement ("variance of dye cost").

A run before an amount still qualifies it ("warranty charge"). Any other run is
context. Skip safety is unchanged: a request with no fact offers only skip.

**Empty counts in scope.**

- "visible" and "permitted" before a counted noun or the entity are scope
  adjectives that restate the release. So is a word of the release's own scope
  name, before the noun that name links to.
- These are consumed in that position only (`Grounded.scoped`). Anywhere else
  they stay unread, and no word is added to the general vocabulary.
- A bare "no" before a counted noun with no value in between is a zero count
  ("no visible operations"). A "no" before a value stays an absence test, and
  "no more than" stays a comparator.
- On an event release such a test is still refused at lowering, since an entity
  without rows cannot be observed.

## Assessment: why so few hard numeric inputs reach a calculation

These points are read from the code. None of them was measured, and the ones
marked as hypotheses need a measurement before they are used to plan work.

- **Closure is conjunctive.** Every stage fails closed on its own: vocabulary,
  unit head, each number's comparator and unit, each cue's binding, the shared
  request reader, the screen. A long multi-clause question must pass all of
  them, and one unread paraphrase of a released field or state is enough to stop
  the whole question. That is the intended behaviour. Hypothesis, not measured:
  the share of questions offered anything falls as the number of clauses grows.
  How fast it falls is unknown.
- **A closed vocabulary cannot tell a synonym of a released name from an
  unreleased fact.** The path refuses both, so coverage is capped by how far the
  vocabulary extends, not by the compiler. Hypothesis, not measured: some unread
  words in hard questions are paraphrases of released names rather than new
  facts. Their share is unknown.
- **Composition depth exceeds the bounded shapes.** The builder admits one
  comparison, one temporal cue, no subtraction under grouping and no calendar
  periods. The program language has no date literals or ratios. Questions that
  combine several operators (periods, a comparison inside a temporal window, a
  subtraction inside a grouping, ratios) therefore cannot be offered.
- **Model-written programs.** Revision 3 records that the local model's written
  programs failed syntax. How often a written program fails syntax compared with
  meaning was not measured. The builder exists so that a bounded choice is
  offered where it can be enumerated, and it covers only what it can enumerate.

## Proposed next step

Separate reading from composing, and make vocabulary a governed artefact rather
than a heuristic.

1. **Span roles, not words.** Segment the question into spans and give each span
   exactly one role from a closed set: measure head, population, released value
   (with its release token), number with unit, temporal relation, comparison
   side, context, or candidate missing fact.
   - Deterministic rules assign every role they can prove, as today.
   - For the remaining spans only, one constrained call chooses a role from an
     enum built per span: the grounded options for that span, plus "fact" and
     "context". This is a small, flat grammar, unlike a program.
2. **Compose deterministically from roles.** The builder enumerates programs
   from the role table instead of from cue heuristics. Every program still
   passes the same check, compile, screen and admission chain, and ambiguity
   stays visible as options.
3. **Governed synonyms.** A span the model labels as a released value or field
   becomes a proposed synonym of the release, approved by a person, never used
   silently. That follows S2: the model proposes, the platform executes. Over
   time, coverage grows by approval instead of by widening closed lists in code.
4. **Coverage measured by construction.** Generate paraphrase families from
   typed plans: one plan, many wordings that use only released vocabulary and
   closed operators. Measure how many are read back to the same plan. This needs
   no client data, questions or archives, and it tells apart vocabulary,
   composition and grammar gaps before any benchmark is run.

## Extension path

- New operator: add a closed form to `synth_program` with its canonical rendering;
  lower it in `synth_lower` only to operations the compiler already accepts; tie it
  to a closed cue in `synth_check._wording`; add an example with a plan written
  from the wording.
- Wider vocabulary: add words to the closed sets in `synth_ground`, each with the
  obligation that keeps it from being dropped.
- No literal, case text, domain value or benchmark item belongs in any of these
  files. All vocabulary comes from the release and the question.
