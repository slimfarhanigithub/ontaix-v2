"""Trace of the requirements and acceptance criteria of the kit to the tests that prove them.

Run from anywhere: `python tools/trace.py --report W0` or `python tools/trace.py --gate W0`, with
`--results PATH` (a JUnit XML file or a folder of them, repeatable) to add the outcome of a run.

It reads the requirements and the stories with the rules of `tools/check-kit.py`, scans the test
sources for tags, matches the tagged tests to the JUnit results of pytest, vitest and Playwright,
and writes `trace.md`, `trace.json` and `summary.md`.

A tag is a line comment directly above a test, a group (`class Test*`, `describe`) or, with the
flag `[file]`, anywhere in a file: `# proves: US-022/C7 FR-MOD-03` or `// proves: US-001/C10 [part]`.
`US-nnn/Cn` is criterion n of the story, counted in the order of its bullet list; `[part]` lists the
test without counting it as proof.

- `--report Wn` never fails. Its summary lists the gaps of waves W0 to Wn.
- `--gate Wn` fails (exit 1) when an acceptance criterion of a story of W0 to Wn, or a requirement
  marked Must or Version 1.1 whose first story is in W0 to Wn, does not pass, or when a tag is
  malformed or names something that does not exist.
- `--require-gate-artifacts` additionally checks the full set of uploaded suites in the gate's
  download directory, including shards with no tagged tests.

A requirement whose stories all belong to W0 to Wn passes a gate Wn on a passing test that proves
it whole. A requirement that a story of a later wave also cites passes a gate Wn when every
criterion of the stories of W0 to Wn that cite it passes and at least one of its tests, full or
`[part]`, passed while none failed; the report shows it as "passing for Wn, continues in W...",
and its later parts are gated at their own waves, where it must pass whole once its last story is
in the gate.

Standard library only; Python 3.12; Windows and Linux.
"""

from __future__ import annotations

import argparse
import ast
import collections
import io
import json
import re
import subprocess
import sys
import tokenize
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Identifier patterns, as `tools/check-kit.py` writes them.
RID = r"(?:FR|NFR)-[A-Z0-9]+-\d\d"
STORY_ID = r"US-\d\d\d"
CRITERION_ID = rf"{STORY_ID}/C\d+"

TAG_RE = re.compile(r"^\s*(?:#|//|/\*+|\*)\s*proves:\s*(?P<body>.*?)\s*(?:\*/)?\s*$")
FLAGS = {"part", "file"}

TS_DECL_RE = re.compile(r"^\s*(?P<fn>describe|it|test)(?P<mods>(?:\s*\.\s*\w+)*)\s*\(")
TS_STRING_RE = re.compile(r"""(['"`])((?:\\.|(?!\1).)*)\1""")
TS_NOT_A_TEST = {
    "beforeEach",
    "afterEach",
    "beforeAll",
    "afterAll",
    "use",
    "step",
    "extend",
    "info",
    "setTimeout",
    "expect",
    "configure",
}

TEST_FILE_RE = re.compile(r"(?:^|/)(?:test_[^/]*\.py|[^/]*_test\.py|[^/]*\.(?:test|spec)\.[cm]?[jt]sx?)$")
SKIPPED_PREFIXES = ("reference/", "docs/", "node_modules/")
SKIPPED_PARTS = ("/node_modules/",)

GATED_PRIORITIES = ("Must", "Version 1.1")

# Paths under the gate's JUnit download directory. A full run includes the entire Python
# matrix in declaration order. Vitest identifies tests by file without a directory prefix.
GATE_ARTIFACTS: dict[str, str | None] = {
    "junit-python-0/pytest.xml": "apps/api",
    "junit-python-1/pytest.xml": "apps/gateway",
    "junit-python-2/pytest.xml": "packages/connectors",
    "junit-python-3/pytest.xml": "packages/engine",
    "junit-studio/vitest.xml": None,
    "junit-e2e/junit.xml": "tests/e2e",
    **{f"junit-screens-{shard}/junit.xml": "tests/screenshots" for shard in range(1, 5)},
    "junit-tools/pytest.xml": "tools",
    "junit-gate-upgrade/upgrade.xml": "apps/api",
    "junit-gate-reference-data/reference-data.xml": "tests/reference-data",
    "junit-gate-reference-data-stack/reference-data-stack.xml": "tests/reference-data",
}


@dataclass
class Requirement:
    id: str
    priority: str
    text: str
    stories: list[str] = field(default_factory=list)
    wave: str | None = None


@dataclass
class Criterion:
    id: str
    story: str
    wave: str
    text: str


@dataclass
class Story:
    id: str
    title: str
    wave: str
    criteria: list[Criterion]
    refs: list[str]


@dataclass
class Kit:
    requirements: dict[str, Requirement]
    stories: dict[str, Story]

    @property
    def criteria(self) -> dict[str, Criterion]:
        return {c.id: c for s in self.stories.values() for c in s.criteria}


@dataclass
class TaggedTest:
    """A test, a group of tests (a class or a describe block) or a whole file that a tag names."""

    framework: str
    file: str
    line: int
    kind: str
    title: str
    cls: str | None
    names: list[str]
    part: bool
    status: str = "not run"
    matched: int = 0

    @property
    def id(self) -> str:
        if self.kind == "file":
            return self.file
        if self.framework == "pytest":
            return "::".join(
                p for p in (self.file, self.cls, self.title if self.kind == "test" else None) if p
            )
        return f"{self.file} > {self.title}"


@dataclass
class Problem:
    file: str
    line: int
    message: str


@dataclass
class TestCase:
    classname: str
    name: str
    status: str
    prefix: str | None


def check_gate_artifacts(directory: Path, reports: dict[Path, list[TestCase] | None]) -> list[Problem]:
    """The full gate must see a run of each suite, even when other suites prove every tag."""
    problems = []
    prior: dict[str, dict[Path, set[tuple[str, str]]]] = {}
    for name, prefix in GATE_ARTIFACTS.items():
        path = directory / name
        cases = reports.get(path)
        if path not in reports:
            problems.append(Problem(path.as_posix(), 0, "missing required JUnit report"))
        elif cases is None:
            continue  # The reader has already recorded the specific XML error.
        elif not any(case.status != "skipped" for case in cases):
            problems.append(Problem(path.as_posix(), 0, "no test ran in this required JUnit report"))
        elif any(case.status == "failed" for case in cases):
            problems.append(Problem(path.as_posix(), 0, "failed test in a required JUnit report"))
        elif any(case.prefix != prefix for case in cases):
            problems.append(Problem(path.as_posix(), 0, f"expected results for {prefix or 'Studio'}"))
        elif prefix in {"tests/screenshots", "tests/reference-data", "apps/api"}:
            # Shards and the two reference selections partition their suites. Upgrade tests
            # also run in the full API job, but the two reports must never be identical.
            identities = {(case.classname, case.name) for case in cases}
            previous = prior.setdefault(prefix, {})
            for other, seen in previous.items():
                if identities == seen:
                    problems.append(Problem(path.as_posix(), 0, f"identical test cases to {other.as_posix()}"))
                elif prefix != "apps/api" and not identities.isdisjoint(seen):
                    problems.append(Problem(path.as_posix(), 0, f"test cases overlap with {other.as_posix()}"))
            previous[path] = identities
    return problems


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    kit = read_kit(ROOT)
    tests, problems = scan_sources(ROOT, _source_files(ROOT))
    problems += check_names(kit, tests)
    cases: list[TestCase] = []
    reports: dict[Path, list[TestCase] | None] = {}
    seen: set[Path] = set()
    for given in args.results:
        for path in _xml_files(Path(given)):
            resolved = path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            try:
                rows = read_junit(path)
                reports[path] = rows
                cases.extend(rows)
            except ET.ParseError as error:
                reports[path] = None
                problems.append(Problem(path.as_posix(), 0, f"not a readable JUnit XML file: {error}"))
    if args.require_gate_artifacts:
        problems += check_gate_artifacts(Path(args.results[0]), reports)
    apply_results(tests, cases)
    mode, wave = ("gate", args.gate) if args.gate else ("report", args.report)
    trace = build_trace(
        kit, tests, problems, mode=mode, wave=wave, result_files=list(reports), testcases=len(cases)
    )
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "trace.json").write_text(json.dumps(trace, indent=2) + "\n", encoding="utf-8")
    (out / "trace.md").write_text(render_markdown(trace, full=True), encoding="utf-8")
    (out / "summary.md").write_text(render_markdown(trace, full=False), encoding="utf-8")
    # The summary quotes test titles ("⋯", "›"), which a Windows console code page cannot encode.
    sys.stdout.reconfigure(encoding="utf-8")
    print(render_markdown(trace, full=False))
    if mode == "gate" and trace["gate"]["blocking"]:
        return 1
    return 0


def read_kit(root: Path) -> Kit:
    """Read the requirements and the stories, following the rules of `tools/check-kit.py`.

    A requirement is a row `| FR-... |` of the requirements; its priority is the bold word that
    opens its text (Later, Version 1.1, Should), Must otherwise. A story is a heading
    `### US-nnn Title — Wn`; its body ends at the next `---` line or `## ` heading; each line of
    its body that starts with `- ` is an acceptance criterion, numbered C1, C2... in that order;
    its `Refs:` line names its requirements, ranges `A to B` included. `tools/tests` checks that
    these counts agree with what `tools/check-kit.py` prints.
    """
    req = (root / "docs/01-product-requirements.md").read_text(encoding="utf-8")
    requirements: dict[str, Requirement] = {}
    for rid, text in re.findall(rf"^\| ({RID}) \| (.*) \|$", req, flags=re.MULTILINE):
        priority = "Must"
        for word in ("Later", "Version 1.1", "Should"):
            if text.startswith(f"**{word}**"):
                priority = word
        requirements[rid] = Requirement(rid, priority, _short(text))
    known = set(requirements)
    st = (root / "docs/02-user-stories.md").read_text(encoding="utf-8")
    stories: dict[str, Story] = {}
    for block in re.split(r"^### ", st, flags=re.MULTILINE)[1:]:
        head = re.match(rf"({STORY_ID}) (.*?) — (W\d)", block)
        if not head:
            continue
        sid, title, wave = head.groups()
        body = block.split("\n", 1)[1] if "\n" in block else ""
        body = body.split("\n---\n")[0].split("\n## ")[0]
        bullets = re.findall(r"(?m)^- (.*)$", body)
        criteria = [Criterion(f"{sid}/C{n}", sid, wave, _short(t)) for n, t in enumerate(bullets, 1)]
        rm = re.search(r"^Refs: (.*)$", body, flags=re.MULTILINE)
        refs = sorted(expand_requirements(rm.group(1), known)) if rm else []
        stories[sid] = Story(sid, title, wave, criteria, refs)
    for story in stories.values():
        for rid in story.refs:
            if rid in requirements:
                r = requirements[rid]
                r.stories.append(story.id)
                if r.wave is None or int(story.wave[1:]) < int(r.wave[1:]):
                    r.wave = story.wave
    return Kit(requirements, stories)


def expand_requirements(text: str, known: set[str]) -> set[str]:
    """Requirement ids named in a text, `FR-X-01 to FR-X-04` expanded, as `tools/check-kit.py` does."""
    out: set[str] = set()
    for a, b in re.findall(rf"({RID}) to ({RID})", text):
        pa, na = a.rsplit("-", 1)
        pb, nb = b.rsplit("-", 1)
        if pa == pb:
            for n in range(int(na), int(nb) + 1):
                out.add(f"{pa}-{n:0{len(na)}d}")
    out |= set(re.findall(RID, text))
    return {r for r in out if r in known} if known else out


def scan_sources(root: Path, files: list[str]) -> tuple[list[TaggedTest], list[Problem]]:
    tests: list[TaggedTest] = []
    problems: list[Problem] = []
    for rel in files:
        try:
            lines = (root / rel).read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        if not any(TAG_RE.match(line) for line in lines):
            continue
        scan = _scan_python if rel.endswith(".py") else _scan_typescript
        found, issues = scan(rel, lines)
        tests += found
        problems += issues
    return tests, problems


def parse_tag(body: str) -> tuple[list[str], set[str], list[str]]:
    """Split the body of a tag into its ids, its flags and the words it does not understand."""
    flags: set[str] = set()
    for group in re.findall(r"\[([^\]]*)\]", body):
        flags |= {f.strip() for f in group.split(",") if f.strip()}
    body = re.sub(r"\[[^\]]*\]", " ", body)
    ids, unknown = [], []
    for word in re.split(r"[\s,]+", body):
        if not word:
            continue
        if re.fullmatch(CRITERION_ID, word) or re.fullmatch(RID, word):
            ids.append(word)
        else:
            unknown.append(word)
    unknown += sorted(f"[{f}]" for f in flags - FLAGS)
    return ids, flags & FLAGS, unknown


def check_names(kit: Kit, tests: list[TaggedTest]) -> list[Problem]:
    problems = []
    criteria = kit.criteria
    for t in tests:
        for name in t.names:
            if "/" in name:
                if name.split("/")[0] not in kit.stories:
                    problems.append(Problem(t.file, t.line, f"unknown story in {name}"))
                elif name not in criteria:
                    problems.append(Problem(t.file, t.line, f"unknown criterion {name}"))
            elif name not in kit.requirements:
                problems.append(Problem(t.file, t.line, f"unknown requirement {name}"))
    return problems


def read_junit(path: Path, repository: Path = ROOT) -> list[TestCase]:
    """Read the test cases of a JUnit XML file of pytest, vitest or Playwright.

    A suite named after a folder of the repository (pytest `-o junit_suite_name=apps/api`, the
    `suiteName` of the Playwright reporter) limits its cases to the test files of that folder.
    """
    root = ET.parse(path).getroot()
    cases = []
    top = root.get("name") if root.tag == "testsuites" else None
    for suite in root.iter("testsuite"):
        prefix = _directory_prefix(suite.get("name"), repository) or _directory_prefix(top, repository)
        for case in suite.findall("testcase"):
            if case.find("failure") is not None or case.find("error") is not None:
                status = "failed"
            elif case.find("skipped") is not None:
                status = "skipped"
            else:
                status = "passed"
            classname = (case.get("classname") or "").replace("\\", "/")
            cases.append(TestCase(classname, case.get("name") or "", status, prefix))
    return cases


def apply_results(tests: list[TaggedTest], cases: list[TestCase]) -> None:
    for t in tests:
        statuses = [c.status for c in cases if matches(t, c)]
        t.matched = len(statuses)
        if not statuses:
            t.status = "not run"
        elif "failed" in statuses:
            t.status = "failed"
        elif "passed" in statuses:
            t.status = "passed"
        else:
            t.status = "skipped"


def matches(t: TaggedTest, case: TestCase) -> bool:
    """Whether a JUnit test case is the tagged test, or one of the tests of its group or file."""
    if case.prefix and not t.file.startswith(case.prefix.rstrip("/") + "/"):
        return False
    if t.framework == "pytest":
        return _matches_pytest(t, case)
    path = case.classname
    if not path or not (t.file == path or t.file.endswith("/" + path)):
        return False
    if t.kind == "file":
        return True
    # Playwright joins titles with "›" and vitest with ">"; a "›" written in a title is read the
    # same way on both sides.
    name = re.sub(r"\s*›\s*", " > ", case.name)
    title = _title_pattern(re.sub(r"\s*›\s*", " > ", t.title))
    if t.kind == "group":
        return re.search(rf"(?:^| > ){title} > ", name) is not None
    return re.search(rf"(?:^| > ){title}(?: @\S+)*$", name) is not None


def build_trace(
    kit: Kit,
    tests: list[TaggedTest],
    problems: list[Problem],
    *,
    mode: str,
    wave: str | None,
    result_files: list[Path],
    testcases: int,
) -> dict:
    by_name: dict[str, list[TaggedTest]] = collections.defaultdict(list)
    for t in tests:
        for name in t.names:
            by_name[name].append(t)
    limit = int(wave[1:]) if wave else None

    def entry(name: str) -> dict:
        proving = [t for t in by_name.get(name, []) if not t.part]
        partial = [t for t in by_name.get(name, []) if t.part]
        return {
            "status": _status(proving, partial),
            "tests": [_test_ref(t) for t in proving],
            "partial_tests": [_test_ref(t) for t in partial],
        }

    criteria = []
    for story in kit.stories.values():
        for c in story.criteria:
            criteria.append({"id": c.id, "story": c.story, "wave": c.wave, "text": c.text, **entry(c.id)})
    criterion_status = {c["id"]: c["status"] for c in criteria}
    requirements = []
    for r in kit.requirements.values():
        if r.priority == "Later":
            continue
        listed = {
            "id": r.id,
            "priority": r.priority,
            "wave": r.wave,
            "stories": sorted(r.stories),
            "text": r.text,
            **entry(r.id),
            "continues_in": [],
            "open_criteria": [],
        }
        listed["gate_status"] = listed["status"]
        if limit is not None and r.wave is not None and int(r.wave[1:]) <= limit:
            later = {kit.stories[s].wave for s in r.stories if int(kit.stories[s].wave[1:]) > limit}
            if later:
                # Its later parts are gated at their own waves: for this gate it passes on the
                # criteria of waves up to the gate that cite it and on one passing test.
                listed["continues_in"] = sorted(later, key=lambda w: int(w[1:]))
                listed["open_criteria"] = [
                    c.id
                    for s in sorted(r.stories)
                    for c in kit.stories[s].criteria
                    if int(c.wave[1:]) <= limit and criterion_status[c.id] != "passing"
                ]
                listed["gate_status"] = _status_for_wave(by_name.get(r.id, []), listed["open_criteria"])
        requirements.append(listed)
    blocking = []
    if limit is not None:
        for c in criteria:
            if int(c["wave"][1:]) <= limit and c["status"] != "passing":
                blocking.append({"id": c["id"], "status": c["status"]})
        for r in requirements:
            if (
                r["priority"] in GATED_PRIORITIES
                and r["wave"] is not None
                and int(r["wave"][1:]) <= limit
                and r["gate_status"] != "passing"
            ):
                blocking.append({"id": r["id"], "status": _requirement_status_text(r, wave)})
        blocking += [{"id": f"{p.file}:{p.line}", "status": p.message} for p in problems]
    return {
        "mode": mode,
        "wave": wave,
        "results": [p.as_posix() for p in result_files],
        "testcases_read": testcases,
        "summary": _summary(criteria, requirements),
        "gate": {"waves": f"W0 to {wave}" if wave else None, "blocking": blocking},
        "problems": [asdict(p) for p in problems],
        "criteria": criteria,
        "requirements": requirements,
        "tests": [{"id": t.id, **asdict(t)} for t in sorted(tests, key=lambda t: (t.file, t.line))],
    }


def render_markdown(trace: dict, *, full: bool) -> str:
    wave = trace["wave"]
    out = ["# Trace of Requirements and Acceptance Criteria to Tests", ""]
    mode = "gate" if trace["mode"] == "gate" else "report"
    scope = f" for {trace['gate']['waves']}" if wave else ""
    out.append(
        f"Mode: {mode}{scope}. Results read: {len(trace['results'])} JUnit file(s), "
        f"{trace['testcases_read']} test case(s). Proof tags: {len(trace['tests'])}."
    )
    out.append("")
    out += [
        "## Summary by Wave",
        "",
        "| Wave | Criteria | With a test | Passing | Partial only | No test | Requirements (Must) | With a test | Passing |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for w, s in trace["summary"].items():
        c, r = s["criteria"], s["requirements_must"]
        out.append(
            f"| {w} | {c['total']} | {c['with_test']} | {c['passing']} | {c['partial_only']} | "
            f"{c['no_test']} | {r['total']} | {r['with_test']} | {r['passing']} |"
        )
    out.append("")
    if trace["problems"]:
        out += ["## Problems in Tags and Results", ""]
        out += [f"- `{p['file']}:{p['line']}`: {p['message']}" for p in trace["problems"]]
        out.append("")
    if wave:
        limit = int(wave[1:])
        gaps = [c for c in trace["criteria"] if int(c["wave"][1:]) <= limit]
        out += [
            f"## Acceptance Criteria of W0 to {wave}",
            "",
            "| Criterion | Status | Tests | Partial tests |",
            "|---|---|---|---|",
        ]
        for c in gaps:
            out.append(f"| {c['id']} | {c['status']} | {_cell(c['tests'])} | {_cell(c['partial_tests'])} |")
        out.append("")
        reqs = [r for r in trace["requirements"] if r["wave"] is not None and int(r["wave"][1:]) <= limit]
        out += [
            f"## Requirements First Named in W0 to {wave}",
            "",
            "| Requirement | Priority | Wave | Status | Tests |",
            "|---|---|---|---|---|",
        ]
        for r in reqs:
            out.append(
                f"| {r['id']} | {r['priority']} | {r['wave']} | {_requirement_status_text(r, wave)} | "
                f"{_cell(r['tests'] + r['partial_tests'])} |"
            )
        out.append("")
        if trace["mode"] == "gate":
            n = len(trace["gate"]["blocking"])
            out += [f"Gate: {'blocked by ' + str(n) + ' item(s)' if n else 'passes'}.", ""]
    if full:
        out += [
            "## All Acceptance Criteria",
            "",
            "| Criterion | Wave | Status | Tests | Partial tests |",
            "|---|---|---|---|---|",
        ]
        for c in trace["criteria"]:
            out.append(
                f"| {c['id']} | {c['wave']} | {c['status']} | {_cell(c['tests'])} | {_cell(c['partial_tests'])} |"
            )
        out += [
            "",
            "## All Requirements but Later",
            "",
            "| Requirement | Priority | Wave | Stories | Status | Tests | Partial tests |",
            "|---|---|---|---|---|---|---|",
        ]
        for r in trace["requirements"]:
            out.append(
                f"| {r['id']} | {r['priority']} | {r['wave'] or 'none'} | {', '.join(r['stories']) or 'none'} | "
                f"{r['status']} | {_cell(r['tests'])} | {_cell(r['partial_tests'])} |"
            )
        out += [
            "",
            "## Tagged Tests",
            "",
            "| Test | Framework | Names | Part | Result | Cases |",
            "|---|---|---|---|---|---|",
        ]
        for t in trace["tests"]:
            out.append(
                f"| `{t['id']}` | {t['framework']} | {' '.join(t['names'])} | {'yes' if t['part'] else 'no'} | "
                f"{t['status']} | {t['matched']} |"
            )
        out.append("")
    return "\n".join(out)


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--report",
        nargs="?",
        const=None,
        default=False,
        metavar="Wn",
        help="write the trace and never fail; with Wn, list the gaps of W0 to Wn",
    )
    mode.add_argument("--gate", metavar="Wn", help="fail when W0 to Wn has an item without a passing test")
    parser.add_argument(
        "--results",
        action="append",
        default=[],
        metavar="PATH",
        help="a JUnit XML file or a folder searched for *.xml; repeatable",
    )
    parser.add_argument(
        "--require-gate-artifacts",
        action="store_true",
        help="require the gate workflow's complete JUnit directory, including every screenshot shard",
    )
    parser.add_argument("--out", default=str(ROOT / "tests/trace/output"), help="folder for the reports")
    args = parser.parse_args(argv)
    if args.require_gate_artifacts and (not args.gate or len(args.results) != 1):
        parser.error("--require-gate-artifacts needs --gate and one --results directory")
    for value in (args.gate, args.report):
        if isinstance(value, str) and not re.fullmatch(r"W\d", value):
            parser.error(f"a wave is W0 to W9, not {value!r}")
    return args


def _source_files(root: Path) -> list[str]:
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
            capture_output=True,
            check=True,
        ).stdout.decode("utf-8")
        files = [p for p in out.split("\0") if p]
    except (OSError, subprocess.CalledProcessError):
        files = [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()]
    return sorted(
        f
        for f in files
        if TEST_FILE_RE.search(f)
        and not f.startswith(SKIPPED_PREFIXES)
        and not any(part in f"/{f}" for part in SKIPPED_PARTS)
    )


def _scan_python(rel: str, lines: list[str]) -> tuple[list[TaggedTest], list[Problem]]:
    """Tags are real comments (found by `tokenize`, so text in a string is never a tag); tests are
    the functions `test*` and the classes `Test*` of the syntax tree, a test starting at its first
    decorator. A tag applies to the test that follows it, with only blank or comment lines between.
    """
    source = "\n".join(lines) + "\n"
    try:
        tree = ast.parse(source)
        comments = [
            (tok.start[0], tok.string)
            for tok in tokenize.generate_tokens(io.StringIO(source).readline)
            if tok.type == tokenize.COMMENT
        ]
    except (SyntaxError, tokenize.TokenError) as error:
        return [], [Problem(rel, getattr(error, "lineno", 0) or 0, f"cannot be read: {error}")]
    starts: dict[int, tuple[str, str, str | None]] = {}

    def visit(node: ast.AST, classes: list[str]) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.ClassDef):
                if child.name.startswith("Test"):
                    first = min([child.lineno] + [d.lineno for d in child.decorator_list])
                    starts[first] = ("group", child.name, ".".join(classes + [child.name]))
                visit(child, classes + [child.name])
            elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) and child.name.startswith("test"):
                first = min([child.lineno] + [d.lineno for d in child.decorator_list])
                starts[first] = ("test", child.name, ".".join(classes) or None)

    visit(tree, [])
    tests, problems = [], []
    for n, text in comments:
        tag = TAG_RE.match(text)
        if not tag:
            continue
        ids, flags, unknown = parse_tag(tag.group("body"))
        problems += [Problem(rel, n, f"not an id or a flag: {word}") for word in unknown]
        if not ids:
            problems.append(Problem(rel, n, "a tag names nothing"))
            continue
        if "file" in flags:
            tests.append(TaggedTest("pytest", rel, n, "file", rel, None, ids, "part" in flags))
            continue
        j = n + 1
        while (
            j <= len(lines)
            and j not in starts
            and (not lines[j - 1].strip() or lines[j - 1].lstrip().startswith("#"))
        ):
            j += 1
        if j not in starts:
            problems.append(Problem(rel, n, "a tag is not followed by a test"))
            continue
        kind, name, cls = starts[j]
        tests.append(TaggedTest("pytest", rel, n, kind, name, cls, ids, "part" in flags))
    return tests, problems


def _scan_typescript(rel: str, lines: list[str]) -> tuple[list[TaggedTest], list[Problem]]:
    framework = (
        "playwright" if ".spec." in rel or rel.startswith(("tests/e2e/", "tests/screenshots/")) else "vitest"
    )
    tests, problems = [], []
    pending: list[tuple[int, list[str], bool]] = []
    in_comment = False
    for n, line in enumerate(lines, 1):
        stripped = line.strip()
        tag = TAG_RE.match(line)
        if tag:
            ids, flags, unknown = parse_tag(tag.group("body"))
            for word in unknown:
                problems.append(Problem(rel, n, f"not an id or a flag: {word}"))
            if not ids:
                problems.append(Problem(rel, n, "a tag names nothing"))
            elif "file" in flags:
                tests.append(TaggedTest(framework, rel, n, "file", rel, None, ids, "part" in flags))
            else:
                pending.append((n, ids, "part" in flags))
            in_comment = stripped.startswith("/*") and "*/" not in stripped
            continue
        if in_comment:
            in_comment = "*/" not in stripped
            continue
        if not stripped or stripped.startswith(("//", "*", "/*")):
            in_comment = stripped.startswith("/*") and "*/" not in stripped
            continue
        decl = TS_DECL_RE.match(line)
        mods = re.findall(r"\w+", decl.group("mods")) if decl else []
        if decl and not set(mods) & TS_NOT_A_TEST:
            kind = "group" if decl.group("fn") == "describe" or "describe" in mods else "test"
            text = " ".join(lines[n - 1 : n + 4])[decl.end() - 1 :]
            if "each" in mods:
                text = text[_after_parentheses(text) :]
            title = TS_STRING_RE.search(text)
            if not title:
                problems += [
                    Problem(rel, tag_line, "the tagged test has no literal title")
                    for tag_line, _, _ in pending
                ]
            else:
                for tag_line, ids, part in pending:
                    tests.append(TaggedTest(framework, rel, tag_line, kind, title.group(2), None, ids, part))
            pending = []
        elif pending:
            problems += [
                Problem(rel, tag_line, "a tag is not followed by a test") for tag_line, _, _ in pending
            ]
            pending = []
    problems += [Problem(rel, tag_line, "a tag is not followed by a test") for tag_line, _, _ in pending]
    return tests, problems


def _matches_pytest(t: TaggedTest, case: TestCase) -> bool:
    module = t.file[:-3].replace("/", ".")
    base = module.rsplit(".", 1)[-1]
    parts = case.classname.split(".")
    if base not in parts:
        return False
    i = parts.index(base)
    head, rest = ".".join(parts[: i + 1]), parts[i + 1 :]
    if not (module == head or module.endswith("." + head)):
        return False
    if t.kind == "file":
        return True
    wanted = t.cls.split(".") if t.cls else []
    if t.kind == "group":
        return rest[: len(wanted)] == wanted
    return rest == wanted and (case.name == t.title or case.name.startswith(t.title + "["))


def _after_parentheses(text: str) -> int:
    """The index just past the balanced parentheses that open `text`: the table of `it.each(...)`."""
    depth = 0
    for i, ch in enumerate(text):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i + 1
    return len(text)


def _title_pattern(title: str) -> str:
    """A regular expression for a title that may hold template or printf placeholders."""
    out = []
    for piece in re.split(r"(\$\{[^}]*\}|%[sdifjoO#%]|\$\w+)", title):
        if not piece:
            continue
        if re.fullmatch(r"\$\{[^}]*\}|%[sdifjoO#%]|\$\w+", piece):
            out.append(".*?")
        else:
            out.append(re.escape(piece.replace("\\'", "'").replace('\\"', '"')))
    return "".join(out)


def _directory_prefix(name: str | None, root: Path) -> str | None:
    """The suite name of a JUnit file when it is a folder of the repository: the tests come from it."""
    if not name or name.startswith(("/", ".")) or not re.fullmatch(r"[\w.\-/]+", name):
        return None
    return name.rstrip("/") if (root / name).is_dir() else None


def _xml_files(path: Path) -> list[Path]:
    if path.is_dir():
        return sorted(path.rglob("*.xml"))
    return [path] if path.is_file() else []


def _status(proving: list[TaggedTest], partial: list[TaggedTest]) -> str:
    if not proving:
        return "partial only" if partial else "no test"
    statuses = {t.status for t in proving}
    if "failed" in statuses:
        return "failing"
    if statuses == {"passed"}:
        return "passing"
    return "not run"


def _status_for_wave(tests: list[TaggedTest], open_criteria: list[str]) -> str:
    """The status, for a gate, of a requirement that continues in a later wave: every criterion
    of the gated waves that cites it passes, and at least one of its tests, full or `[part]`,
    passed while none failed."""
    statuses = {t.status for t in tests}
    if "failed" in statuses:
        return "failing"
    if open_criteria:
        return "criteria open"
    if "passed" in statuses:
        return "passing"
    return "not run" if tests else "no test"


def _requirement_status_text(r: dict, wave: str | None) -> str:
    if not r.get("continues_in"):
        return r["gate_status"]
    later = ", ".join(r["continues_in"])
    if r["gate_status"] == "passing":
        return f"passing for {wave}, continues in {later}"
    opened = f" ({', '.join(r['open_criteria'])})" if r["gate_status"] == "criteria open" else ""
    return f"{r['gate_status']}{opened} for {wave}, continues in {later}"


def _summary(criteria: list[dict], requirements: list[dict]) -> dict:
    waves = sorted(
        {c["wave"] for c in criteria} | {r["wave"] for r in requirements if r["wave"]},
        key=lambda w: int(w[1:]),
    )
    out = {}
    for w in waves:
        cs = [c for c in criteria if c["wave"] == w]
        rs = [r for r in requirements if r["wave"] == w and r["priority"] == "Must"]
        out[w] = {
            "criteria": {
                "total": len(cs),
                "with_test": sum(1 for c in cs if c["tests"]),
                "passing": sum(1 for c in cs if c["status"] == "passing"),
                "partial_only": sum(1 for c in cs if c["status"] == "partial only"),
                "no_test": sum(1 for c in cs if c["status"] == "no test"),
            },
            "requirements_must": {
                "total": len(rs),
                "with_test": sum(1 for r in rs if r["tests"] or (r["continues_in"] and r["partial_tests"])),
                "passing": sum(1 for r in rs if r["gate_status"] == "passing"),
            },
        }
    return out


def _test_ref(t: TaggedTest) -> str:
    return t.id


def _cell(items: list[str]) -> str:
    if not items:
        return ""
    return "<br>".join(f"`{i}`" for i in items)


def _short(text: str, limit: int = 160) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


if __name__ == "__main__":
    sys.exit(main())
