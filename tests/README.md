# Tests

This folder holds the suites that run on the whole product: `e2e/` (the Studio against the real API) and `screenshots/` (every scene against its baseline). Unit and integration tests live beside their code: `apps/*/tests/` (pytest) and `apps/studio/src/**/*.test.ts(x)` (vitest). The tests of the tools of the repository live in `tools/tests/`.

## Screenshot Baselines

Every scene of `screenshots/` is compared with two baselines, kept side by side in `baselines/` (and `showcase/baselines/`):

| Baseline | File | Compared | Catches |
|---|---|---|---|
| Image | `{scene}-light-{width}x{height}-{platform}.png`, one per platform (`win32`, `linux`) | At 0.1 percent of pixels (`TOLERANCE` in `harness.ts`), for the anti-aliasing that changes from run to run | Layout, colour, spacing, drawing on the canvas |
| Text | `{scene}-light-{width}x{height}-text.yml`, one for every platform | Exactly | A changed label, value or count, an added or removed control, a changed state (`[disabled]`, `[selected]`, `[expanded]`), and every text the canvas draws in view, however thin and small |

The text baseline includes the accessibility tree of the page (Playwright `ariaSnapshot`), the dialog buttons and `aria-hidden` labels that intersect the viewport and pass the browser’s visibility check, and the texts each canvas draws in view, at an opacity of at least 5 percent, in the order drawn, in the frame that follows the picture (one tick of the fake clock; recording every frame would slow the long scenes). It holds no position, size or colour, and every scene runs in UTC, so it is the same on Windows and Linux. A source name measured as one label and then drawn as two consecutive visible lines in the same column is recorded as one label. Platform images still check the line breaks. A scene whose picture is a clip (the proposal bar) compares the text of its whole page.

`--update-snapshots` writes both. A text baseline that changes is reviewed as a diff in the pull request: every changed line is a change of what the screen says, and needs its reason.

## What a Test Proves

Every acceptance criterion and every requirement of version 1 is proven by tests that name it (US-147, NFR-PRT-04). A test names what it proves with a `proves:` tag: one line comment directly above the test, in every language and every framework.

```python
# proves: US-022/C7
async def test_edit_concept_label_rebuilds_texts_and_rewrites_dependants(...): ...
```

```ts
// proves: US-010/C4
it('sends a detected ontology to ontology import in the detected format', async () => { ... });
```

### The Identifiers

| Identifier | Means | Example |
|---|---|---|
| `US-nnn/Cn` | Acceptance criterion `n` of story `US-nnn`, counted in the order of the story's bullet list in `docs/02-user-stories.md`, from 1 | `US-001/C10` |
| `FR-XXX-nn`, `NFR-XXX-nn` | A requirement of `docs/01-product-requirements.md` | `NFR-SEC-01` |

A tag holds one or more identifiers, separated by spaces or commas. A story alone (`US-007`) is not an identifier: a test proves a criterion of it.

### What a Tag Applies To

| The tag is above | It applies to |
|---|---|
| A test: `def test_*`, `it(...)`, `test(...)`, with its decorators | That test, all its parameter sets included |
| A group: `class Test*`, `describe(...)`, `test.describe(...)` | Every test of the group |
| Anywhere, with the flag `[file]` | Every test of the file |

Only blank lines and other comments may stand between a tag and its test. A tag that is followed by something else, that names an identifier that does not exist, or that holds a word that is neither an identifier nor a flag is a problem of the trace, and a problem blocks a gate.

### Flags

Flags come in square brackets at the end of the tag.

- `[part]`: the test proves only a part of what it names. It is listed in the trace, but it does not count as proof: the criterion stays "partial only" until a test without `[part]` proves it. Use it whenever a test covers a fragment of a criterion, or proves it against an earlier shape of the product (the drawer of v1 for the inspector of V2, for example).
- `[file]`: the tag applies to every test of the file (`# proves: US-007/C1 [file]`). Use it for a suite that a criterion names as a whole, such as "the v1 acceptance tests for sign-in pass".

A tag never says more than the test asserts: read the test before you tag it, and tag only a test that asserts the behaviour the criterion states, on the real code (D-093). When several tests prove a criterion together, each of them carries the tag without `[part]`, and the criterion passes only when all of them pass.

## The Trace

`tools/trace.py` reads the requirements and the stories with the rules of `tools/check-kit.py`, finds every tag, reads the JUnit results of a run when they are given, and writes `trace.md`, `trace.json` and `summary.md` (default folder `tests/trace/output/`, which is not committed).

```sh
python tools/trace.py --report W0                    # never fails; lists the gaps of W0
python tools/trace.py --report W0 --results junit/   # with the results of a run
python tools/trace.py --gate W3 --results junit/     # fails when W0 to W3 has a gap
python tools/trace.py --gate W0 --results junit/ --require-gate-artifacts  # full gate download
```

| Status | Means |
|---|---|
| passing | Every test that proves it ran and passed (a skipped case inside a passing group does not fail it) |
| failing | One of the tests that prove it failed |
| not run | It has tests, and at least one of them has no result in the files read |
| partial only | Only `[part]` tests name it |
| no test | No test names it |

A requirement belongs to the wave of the first story that names it. The gate of wave `Wn` fails when a criterion of a story of W0 to Wn, or a requirement marked Must or Version 1.1 of W0 to Wn, is not passing, or when a tag has a problem. A requirement marked Should never blocks: it is in the trace when a test names it.

A requirement passes the gate of `Wn` in one of two ways:

| Its stories | It passes the gate of `Wn` when |
|---|---|
| All in W0 to Wn | A test that proves it whole (no `[part]`) passed, as the table above says |
| Some in a wave after Wn | Every criterion of its stories of W0 to Wn passes, and at least one of its tests, with or without `[part]`, passed while none failed. The report shows it as "passing for Wn, continues in W…", or with the criteria still open |

In the summary, a Must counts as “With a test” when at least one test can prove it at the selected gate. A partial test counts only while a later story still covers part of that requirement. The column counts each such requirement once, whether or not its tests ran.

Its later parts are gated at their own waves: at the gate of the wave of its last story it must pass whole again. The stories that cite a requirement are those whose `Refs:` line names it, so a part of a requirement that no later story cites is gated in the wave of its first story.

### Results

The trace matches a JUnit test case to a tag by its file and its name, as each runner writes them:

| Runner | How to write JUnit XML |
|---|---|
| pytest | `pytest --junitxml=junit/pytest.xml -o junit_suite_name=apps/api` (the suite name, a folder of the repository, keeps two packages with a test file of the same name apart) |
| vitest | `vitest run --reporter=default --reporter=junit --outputFile.junit=junit/vitest.xml` |
| Playwright | the `junit` reporter of `tests/e2e/playwright.config.ts`, written to `tests/e2e/output/junit.xml` |

### In the Pipeline

The `trace` job of `.github/workflows/ci.yml` runs on pull requests, manual runs and calls
from the nightly workflow. It downloads the available `junit-*` artifacts, runs the tools
tests and publishes the trace report. A pull request checks the areas it touches. Other
suites appear as "not run". The nightly workflow covers `main`.

Each manual gate includes the nightly set, the upgrade from v1 and both reference data jobs.
This keeps the evidence for US-140 in every cumulative gate. Hosted jobs exclude TPC-H (L-012).
Local reports count each file once even if `--results` paths overlap.
The gate passes `--require-gate-artifacts` with a single results directory. Keep each download
in its own artifact folder. The trace checks the Python packages, Studio, end-to-end tests,
each screenshot shard, tools, upgrade and both reference reports. Missing files, unreadable
results, suites with no executed cases, unexpected suite prefixes and failed cases block the
gate. A failed download also blocks the gate. The trace still reports the gaps it finds.

Screenshot shards must have disjoint test cases. The same applies to the two reference
selections, which run with opposite stack markers. The trace compares class or file and test
name, including skipped cases. The upgrade tests also run in the full API job, so those two
reports may overlap, but copying one in place of the other blocks the gate.

When changing the matrix or the report names, update `GATE_ARTIFACTS` in `tools/trace.py`
and check the inventory against the workflow with `pytest tools/tests`.
