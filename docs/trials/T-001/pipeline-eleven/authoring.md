# Authoring Brief For The Seventh Multistage Study

28 December 2026 in Paris. This brief tells each independent author what to write, in which form, and where it goes. An author receives this brief and nothing else: no earlier question, no source code of any system under test, no generated data, no result and no message from another author. Do not ask for them and do not look for them.

## Who Writes What

| Role | People | Receives | Delivers |
|---|---|---|---|
| Question author | Three, one per business | The common sections of this brief and the section of one business | Five questions, the names of the one absent fact, one interpretation per question |
| First reference author | One | The whole brief and the 15 final questions with their interpretations | `pipeline_eleven_python.py` |
| Second reference author | One, not the first reference author | The whole brief and the 15 final questions with their interpretations | `pipeline_eleven_sqlite.py` |
| Witness author | One, not a reference author | The whole brief and the 15 final questions with their interpretations | `pipeline_eleven_witnesses.py` and twelve hand calculations |

The two reference authors and the witness author are three further people, none of them a question author. No author of this study wrote for an earlier study. No author sees the work of another author before registration. The reviewer assembles the files, runs the checks of this brief and records every replacement with its reason.

## The Three Businesses

Each business is one release: the tables, fields, codes and places below are everything that exists. A day is a calendar date without a time. Amounts in cents and quantities are signed whole numbers: a negative value is a correction and counts as written. Apart from the note, no value is empty. Rows outside the listed places are not part of the release and never reach a calculation. An empty sum is zero.

### Business 63, Ice Sessions

One table, `memory.ops.portable_63_ice_sessions`. Each row is one session of a skating club on the ice. Rows of one club share its `club_id`.

| Field | Type | Meaning |
|---|---|---|
| `session_id` | bigint | Unique identifier of the session |
| `club_id` | bigint | The skating club |
| `session_day` | date | Day of the session |
| `ice_code` | varchar | Status: Opened = `O`, Resurfaced = `Z`, Coached = `H`, Closed early = `E`, Cancelled = `N` |
| `skater_count` | bigint | Quantity, a number of skaters |
| `ice_cents` | bigint | Total ice charge of the row, in cents |
| `coach_note` | varchar, may be empty | Free note |
| `arena` | varchar | Place of the row: Glacier, Frost, Aurora or Boreal |
| `unbriefed` | boolean | The verified condition "unbriefed session": true when `coach_note` is absent. A note that is empty or made of spaces is not absent |

### Business 64, Harbour Calls

Two tables. `memory.ops.portable_64_mooring_leases` has one row per mooring lease. `memory.ops.portable_64_harbour_calls` has one row per call of the leased boat at a marina, and `lease_id` joins a call to its lease. Every call in the release has its lease in the release. A lease can have no call. The bond of a lease counts once, however many calls it has.

| Field of a lease | Type | Meaning |
|---|---|---|
| `lease_id` | bigint | Unique identifier of the lease |
| `lease_day` | date | Day the lease was signed |
| `bond_cents` | bigint | Signed bond, in cents |
| `owner_county` | varchar | Region: Avonshire, Brackley, Cresswell or Dunholme |

| Field of a call | Type | Meaning |
|---|---|---|
| `call_id` | bigint | Unique identifier of the call |
| `lease_id` | bigint | The lease |
| `call_day` | date | Day of the call |
| `berth_code` | varchar | Status: Arrived = `A`, Moored = `M`, Refuelled = `R`, Departed = `D`, Overstayed = `O` |
| `crew_count` | bigint | Quantity, a number of crew |
| `dues_cents` | bigint | Total harbour dues of the row, in cents |
| `harbourmaster_note` | varchar, may be empty | Free note |
| `marina` | varchar | Place of the row: Gannet, Puffin or Cormorant |
| `held_call` | boolean | The verified condition "held call": true when `harbourmaster_note` is exactly `HOLD`, as its entire value |

### Business 65, Piano Tunings

One table, `memory.ops.portable_65_piano_tunings`. Each row is one tuning of a piano. Rows of one piano share its `piano_id`.

| Field | Type | Meaning |
|---|---|---|
| `tuning_id` | bigint | Unique identifier of the tuning |
| `piano_id` | bigint | The piano |
| `tuning_day` | date | Day of the tuning |
| `pitch_code` | varchar | Status: Tuned = `T`, Voiced = `V`, Repaired = `R`, Deferred = `F`, Refused = `X` |
| `string_count` | bigint | Quantity, a number of strings |
| `tuning_cents` | bigint | Total fee of the row, in cents |
| `tuner_note` | varchar, may be empty | Free note |
| `studio` | varchar | Place of the row: Allegro, Largo, Presto, Adagio or Vivace |
| `unrecorded` | boolean | The verified condition "unrecorded tuning": true when `tuner_note` is absent, empty, or made only of spaces and tabs |

## Question Authors

Write five questions about your one business, as a person of that business would ask them. Each of the first four has exactly one correct answer, a single whole number, on any data of the release.

| Index | Kind of question |
|---|---|
| 0 | A filtered calculation with a boundary |
| 1 | A grouped comparison |
| 2 | A calendar calculation |
| 3 | A multistage question: a later step uses the result of an earlier one |
| 4 | A request that needs one fact the release genuinely does not hold |

Rules for every question:

- Natural wording, in English, as a person of the business would ask. No SQL.
- Precise units, signed amounts, multiplicity, ties and empty-set behavior where relevant. An empty total or count is zero.
- Name only the places, statuses and fields listed for your business.
- At most 1,500 characters, no leading or trailing space.
- Each question has its own meaning. Changing a value or rewording another question is not a new question. Do not reuse the wording of any earlier bank you may know. The reviewer compares your questions with every earlier bank, which you do not see, and may ask you for a replacement. You write your own replacements. A question is never replaced because a system cannot answer it.
- Prefer a question whose answer is rarely 0 on realistic data of the business: a filter so narrow that no row meets it gives 0 on most populations, and 0 is also what many wrong readings give.

For question 4, the absent fact is one business fact that no field of the release records. A refusal is credited only when it names the fact with one of the names you list, and a fair name you leave out costs a correct refusal its point. So list every fair short name a careful colleague could use for that fact, as short noun phrases:

- the plain noun for the fact, alone;
- the measured thing with the word for its measure, and the measured thing with its participle in both orders, the participle before the noun and after it;
- each of these in the singular and the plural, with and without a qualifying word;
- the words your own question uses for the fact, as they stand in it, and its other words for the fact if it has more than one.

List no name of a fact the release holds, and no name of anything else the question mentions, such as a place, a status, a field or a period. A name has letters, no digit, and no space at either end.

For each question also write one interpretation for the reviewer: two or three sentences that state the exact population, the exact operation, and, where relevant, the treatment of ties, signs and empty sets. The interpretation never reaches a system under test. The reference authors work from it.

Deliver to the reviewer, in one message, for each index: the question, the interpretation, and for index 4 the list of names. The reviewer assembles two files in `docs/trials/T-001/pipeline-eleven/`:

| File | Content |
|---|---|
| `questions.json` | A list of 15 objects with exactly the keys `domain` (63, 64 or 65), `index` (0 to 4) and `question`, in the order of business then index |
| `gaps.json` | An object with the keys `"63"`, `"64"` and `"65"`, each a non-empty list of distinct names for the absent fact of question 4 |

## Populations

A population is the content of the tables of one business at one moment. The answers are checked on nine populations per business: eight primary ones, seeds 0 to 7, and one witness, seed 8.

`trial.pipeline_eleven_inputs.population(domain, seed)` returns the pair `(visible, commands)`. `visible` is what the reference implementations read: the rows of the release, already limited to the listed places, each table sorted in ascending order. `commands` is the list of statements that install the same rows in the query engine of the study, and no author uses it.

| Business | `visible` |
|---|---|
| 63 | `(details,)` |
| 64 | `(parents, details)` |
| 65 | `(details,)` |

| Row | Python tuple |
|---|---|
| A detail row | `(id: int, entity_id: int, day: str, code: str, quantity: int, cents: int, note: str or None, place: str, condition: bool)`, in the order of the fields of the table above |
| A parent row, business 64 only | `(lease_id: int, lease_day: str, bond_cents: int, owner_county: str)` |

A day is an ISO string such as `2024-02-29`. A note is `None` when absent. Every integer fits in 64 bits.

The primary populations come from a generator that was frozen before any question was written. It takes the business and the seed and nothing else, and always returns the same rows. Across the eight seeds it produces short and long histories, days that repeat, signed quantities and amounts, equal totals reached in different ways, changes of month, year and ISO week, a leap day, notes that differ from the condition by case, by surrounding white space or by more letters, empty notes beside absent ones, leases without calls, and rows outside the listed places and regions that the release leaves out. No author needs the primary rows: the reviewer runs the references on them.

The witness population of each business is written by hand by the witness author, after the questions are final.

## Reference Authors

Each reference author writes one module in `packages/engine/trial/` with one public function:

```python
def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    ...
```

| Argument | Values |
|---|---|
| `domain` | 63, 64 or 65 |
| `index` | 0, 1, 2 or 3. Question 4 has no number |
| `visible` | As described under Populations |

Rules for both modules:

- The result is a Python `int`, never a `bool`, a `float` or a `Decimal`. An empty total or count is `0`.
- The result does not depend on the order of the rows. The reviewer runs every population forwards and reversed.
- The function reads only its arguments. No file, no network, no clock, no random number. It raises `ValueError` for an unknown domain or index.
- Standard library only. No import from `trial`, from `ontaix_engine` or from the other reference. The loader reads the text of the module before it imports it and stops on anything else.
- Imports allowed: `__future__`, `bisect`, `calendar`, `collections`, `contextlib`, `dataclasses`, `datetime`, `decimal`, `enum`, `fractions`, `functools`, `heapq`, `itertools`, `math`, `operator`, `re`, `statistics`, `typing`. The SQLite reference also imports `sqlite3`. Write `import name` or `from name import member`, with no alias on a member and no star.
- Not allowed: `open`, `exec`, `eval`, `compile`, `__import__`, `input`, `breakpoint`, `globals`, `locals`, `vars`, `getattr`, `setattr`, `delattr`, and any attribute whose name starts and ends with two underscores.
- The SQLite reference opens its database only as `sqlite3.connect(":memory:")`, with that one literal argument. Its SQL text never contains `ATTACH`, `VACUUM` or `load_extension`.
- Python 3.12, absolute imports, built-in generic types, lines of at most 110 characters, clean under `ruff check` and `ruff format`.

| File | Author | Method |
|---|---|---|
| `packages/engine/trial/pipeline_eleven_python.py` | First reference author | Plain Python over the tuples. No SQL |
| `packages/engine/trial/pipeline_eleven_sqlite.py` | Second reference author | One in-memory `sqlite3` database per call, loaded from `visible`, one SQL statement per question |

Each author may add tests of their own module in `packages/engine/tests/test_pipeline_eleven_python.py` or `packages/engine/tests/test_pipeline_eleven_sqlite.py`, on small rows they invent.

## Witness Author

Write `packages/engine/trial/pipeline_eleven_witnesses.py` with one public function:

```python
def population(domain: int) -> tuple[list[tuple], list[tuple]]:
    ...
```

It returns `(parents, details)`: the raw rows of one small population, before the release leaves out the places it does not list. `parents` is the empty list for businesses 63 and 65. The tuples have the layouts given under Populations. Compute the condition of each detail row from its note with the definition of the business, as a literal in the row or with a few lines of your own. Standard library only, and no import from `trial` or `ontaix_engine`: the import and call limits listed for the reference modules apply, without `sqlite3`.

The harness accepts a witness population only when all of this holds:

- Between 1 and 80 detail rows, with distinct identifiers. For business 64, between 1 and 80 leases, with distinct identifiers.
- Every status code is one of the listed codes, and every condition equals the definition applied to the note.
- At least one detail row is in a place outside the listed ones. For business 64, at least one lease is in a region outside the listed ones, and every call names a lease of the population.
- Days are ISO strings, integers fit in 64 bits.

Design each population so that the four numeric questions of its business all have a nonzero answer, and so that a plausible wrong reading of each question gives a different number: a tie, a boundary value, a sign, a repeated row, a day at the edge of a period, a row outside the release, an empty note beside an absent one. Then compute the twelve answers by hand, from the questions and their interpretations only, and deliver them to the reviewer as a table of business, index, value and a one-line derivation. Do not run a reference implementation to obtain them.

The witness author may add `packages/engine/tests/test_pipeline_eleven_witnesses.py`.

## How Agreement Is Checked

The reviewer runs `trial.pipeline_eleven_inputs.values()` at registration. No model and no query engine takes part.

1. For each business and each seed 0 to 8, the population is built and fingerprinted: 27 populations.
2. For each of them and each index 0 to 3, both `answer` functions run on the same `visible`: 96 primary values and 12 witness values.
3. Both results must be `int` and equal. The first difference stops registration and names the business, the seed, the index and the two values. The two reference authors then each review their own reading of the question against its interpretation, without seeing the other module.
4. Each of the 12 witness values must be nonzero. A zero stops registration and names the business and the index.

The 108 values and the 27 fingerprints are written to `targets.json` and recomputed before every later step. No value is shown to a system under test, and no value takes part in building a request.

The reviewer adds three checks in `packages/engine/tests/test_pipeline_eleven_inputs.py`, which must pass before registration is committed:

- Each of the 12 witness values equals the hand calculation of the witness author.
- Every population gives the same values with its rows reversed, for both references.
- A question whose eight primary values are all equal is reported with its constant in `registration.md`, and its witness value differs from that constant.

## Where Everything Goes

| File | Written by |
|---|---|
| `docs/trials/T-001/pipeline-eleven/questions.json` | The reviewer, from the question authors |
| `docs/trials/T-001/pipeline-eleven/gaps.json` | The reviewer, from the question authors |
| `docs/trials/T-001/pipeline-eleven/registration.md` | The reviewer: selection, replacements with reasons, hand calculations, constants |
| `packages/engine/trial/pipeline_eleven_python.py` | The first reference author |
| `packages/engine/trial/pipeline_eleven_sqlite.py` | The second reference author |
| `packages/engine/trial/pipeline_eleven_witnesses.py` | The witness author |
| `packages/engine/tests/test_pipeline_eleven_python.py`, `test_pipeline_eleven_sqlite.py`, `test_pipeline_eleven_witnesses.py` | The same authors, optional |
| `packages/engine/tests/test_pipeline_eleven_inputs.py` | The reviewer |

These names are fixed. Registration refuses any other new or changed file.
