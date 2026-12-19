"""Tests of `tools/trace.py`: the kit it reads, the tags it finds, the results it matches, the gate."""

from __future__ import annotations

import ast
import fnmatch
import importlib.util
import json
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("kit_trace", ROOT / "tools" / "trace.py")
trace = importlib.util.module_from_spec(_spec)
sys.modules["kit_trace"] = trace
_spec.loader.exec_module(trace)


@pytest.fixture(scope="module")
def kit():
    return trace.read_kit(ROOT)


def test_the_kit_is_read_as_check_kit_reads_it(kit) -> None:
    run = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "check-kit.py")],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    printed = run.stdout
    stories = re.search(r"^stories (\d+) (\{.*\})$", printed, flags=re.MULTILINE)
    criteria = re.search(
        r"^acceptance criteria (\d+) version 1 (\d+) should (\d+) version 1\.1 (\d+) later (\d+)$",
        printed,
        flags=re.MULTILINE,
    )
    requirements = re.search(r"^requirements (\d+) ", printed, flags=re.MULTILINE)
    assert stories and criteria and requirements, printed

    assert len(kit.stories) == int(stories.group(1))
    per_wave: dict[str, int] = {}
    for s in kit.stories.values():
        per_wave[s.wave] = per_wave.get(s.wave, 0) + 1
    assert per_wave == ast.literal_eval(stories.group(2))
    assert len(kit.criteria) == int(criteria.group(1))
    assert len(kit.requirements) == int(requirements.group(1))
    priorities = [r.priority for r in kit.requirements.values()]
    assert (
        priorities.count("Must"),
        priorities.count("Should"),
        priorities.count("Version 1.1"),
        priorities.count("Later"),
    ) == tuple(int(x) for x in criteria.groups()[1:])


def test_criteria_are_numbered_in_the_order_of_the_story(kit) -> None:
    story = kit.stories["US-147"]
    assert story.wave == "W0"
    assert [c.id for c in story.criteria] == ["US-147/C1", "US-147/C2", "US-147/C3"]
    assert story.criteria[1].text.startswith("The pipeline produces a trace")
    assert set(story.refs) == {"NFR-PRT-03", "NFR-PRT-04"}


def test_a_requirement_takes_the_wave_of_its_first_story(kit) -> None:
    # US-010 (W0) names FR-CAP-01 to FR-CAP-04 as a range.
    r = kit.requirements["FR-CAP-02"]
    assert "US-010" in r.stories
    assert r.wave == "W0"
    for r in kit.requirements.values():
        if r.stories:
            assert r.wave == min((kit.stories[s].wave for s in r.stories), key=lambda w: int(w[1:]))
        else:
            assert r.wave is None


def test_a_tag_is_split_into_ids_flags_and_unknown_words() -> None:
    assert trace.parse_tag("US-001/C10, NFR-UXA-02 [part]") == (["US-001/C10", "NFR-UXA-02"], {"part"}, [])
    assert trace.parse_tag("US-007/C1 [part, file]")[1] == {"part", "file"}
    ids, flags, unknown = trace.parse_tag("US-001 FR-ACC-1 [maybe]")
    assert ids == [] and flags == set()
    assert unknown == ["US-001", "FR-ACC-1", "[maybe]"]


def test_python_tags_attach_to_the_next_test_class_or_file() -> None:
    source = textwrap.dedent(
        '''\
        """Module."""
        # proves: US-007/C1 [file]

        import pytest


        # proves: US-022/C7
        @pytest.mark.parametrize(
            "x",
            [b"# Plant (", 2],  # (a comment with a bracket
        )
        async def test_edit(x):
            pass


        # proves: US-022/C1 [part]
        class TestApproval:
            # proves: US-022/C3
            # a note between the tag and the test
            def test_own(self):
                """
                # proves: US-001/C2
                """


        # proves: US-001/C1
        value = 3
        '''
    )
    tests, problems = trace._scan_python("apps/api/tests/test_sample.py", source.splitlines())
    found = {(t.kind, t.title, t.cls, tuple(t.names), t.part) for t in tests}
    assert found == {
        ("file", "apps/api/tests/test_sample.py", None, ("US-007/C1",), False),
        ("test", "test_edit", None, ("US-022/C7",), False),
        ("group", "TestApproval", "TestApproval", ("US-022/C1",), True),
        ("test", "test_own", "TestApproval", ("US-022/C3",), False),
    }
    assert [(p.line, p.message) for p in problems] == [(26, "a tag is not followed by a test")]
    _, broken = trace._scan_python("a/test_b.py", ["def test_x(:", "    pass"])
    assert broken and broken[0].message.startswith("cannot be read")


def test_typescript_tags_attach_to_the_next_describe_or_test() -> None:
    source = textwrap.dedent(
        """\
        import { describe, it } from 'vitest';

        // proves: US-001/C10 [part]
        describe('design tokens', () => {
          // proves: US-020/C5
          it.each(['a', 'b'])('pair %s meets its threshold', (x) => {});
          /*
           * proves: US-022/C7
           */
          test.skip(
            `edits ${'the'} draft`,
            () => {},
          );
          test.beforeEach(() => {});
        });

        // proves: US-001/C3
        const x = 1;
        """
    )
    tests, problems = trace._scan_typescript("apps/studio/src/design/x.test.ts", source.splitlines())
    found = {(t.framework, t.kind, t.title, tuple(t.names), t.part) for t in tests}
    assert found == {
        ("vitest", "group", "design tokens", ("US-001/C10",), True),
        ("vitest", "test", "pair %s meets its threshold", ("US-020/C5",), False),
        ("vitest", "test", "edits ${'the'} draft", ("US-022/C7",), False),
    }
    assert [p.message for p in problems] == ["a tag is not followed by a test"]
    pw, _ = trace._scan_typescript(
        "tests/e2e/a.spec.ts", ["// proves: US-007/C1", "test('signs in', () => {});"]
    )
    assert pw[0].framework == "playwright"


def test_a_tag_naming_something_that_does_not_exist_is_a_problem(kit) -> None:
    tests = [
        trace.TaggedTest(
            "pytest",
            "a/test_x.py",
            3,
            "test",
            "test_x",
            None,
            ["US-001/C99", "US-999/C1", "FR-ZZZ-01", "US-001/C1"],
            False,
        )
    ]
    messages = [p.message for p in trace.check_names(kit, tests)]
    assert messages == [
        "unknown criterion US-001/C99",
        "unknown story in US-999/C1",
        "unknown requirement FR-ZZZ-01",
    ]


def test_every_tag_of_the_repository_is_well_formed_and_names_what_exists(kit) -> None:
    """A `proves:` line names criteria and requirements only, and stands above a test; a pointer
    to a decision, an issue or a section of a document is a plain comment (`// see decision 88`)."""
    tests, problems = trace.scan_sources(ROOT, trace._source_files(ROOT))
    problems += trace.check_names(kit, tests)

    assert tests, "the scan found no tag"
    assert [f"{p.file}:{p.line}: {p.message}" for p in problems] == []


def test_results_of_a_real_pytest_run_are_matched_to_the_tagged_tests(tmp_path: Path) -> None:
    project = tmp_path / "pkg"
    (project / "tests").mkdir(parents=True)
    (project / "tests" / "__init__.py").write_text("", encoding="utf-8")
    (project / "tests" / "test_sample.py").write_text(
        textwrap.dedent(
            """\
        import pytest


        def test_passes():
            assert 1 + 1 == 2


        def test_fails():
            assert 1 + 1 == 3


        @pytest.mark.parametrize("n", [1, 2])
        def test_each(n):
            assert n > 0


        class TestGroup:
            def test_inside(self):
                assert True

            @pytest.mark.skip(reason="not here")
            def test_skipped(self):
                pass
        """
        ),
        encoding="utf-8",
    )
    report = tmp_path / "junit.xml"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            "--rootdir",
            str(project),
            f"--junitxml={report}",
            "-o",
            "junit_suite_name=pkg",
            "tests",
        ],
        cwd=project,
        check=False,
        capture_output=True,
    )
    cases = trace.read_junit(report, repository=tmp_path)
    assert len(cases) == 6

    def tagged(kind, title, cls=None, file="pkg/tests/test_sample.py"):
        return trace.TaggedTest("pytest", file, 1, kind, title, cls, ["US-001/C1"], False)

    tests = [
        tagged("test", "test_passes"),
        tagged("test", "test_fails"),
        tagged("test", "test_each"),
        tagged("group", "TestGroup", "TestGroup"),
        tagged("test", "test_skipped", "TestGroup"),
        tagged("file", "pkg/tests/test_sample.py"),
        tagged("test", "test_passes", file="other/tests/test_sample.py"),
    ]
    trace.apply_results(tests, cases)
    assert [(t.status, t.matched) for t in tests] == [
        ("passed", 1),
        ("failed", 1),
        ("passed", 2),
        ("passed", 2),
        ("skipped", 1),
        ("failed", 6),
        ("not run", 0),
    ]


def test_vitest_and_playwright_results_are_matched_by_file_and_title(tmp_path: Path) -> None:
    # The shapes written by the JUnit reporters of vitest 3 and Playwright 1.5x: vitest names the
    # file relative to its root and joins titles with " > "; Playwright joins them with " › ".
    vitest = tmp_path / "vitest.xml"
    vitest.write_text(
        textwrap.dedent(
            """\
        <?xml version="1.0" encoding="UTF-8" ?>
        <testsuites name="vitest tests" tests="3" failures="1">
          <testsuite name="src/design/contrast.test.ts" tests="3">
            <testcase classname="src/design/contrast.test.ts" name="contrast &gt; ink on paper meets its threshold" time="0.01"/>
            <testcase classname="src/design/contrast.test.ts" name="contrast &gt; muted on paper meets its threshold" time="0.01">
              <failure message="below AA"/>
            </testcase>
            <testcase classname="src\\design\\contrast.test.ts" name="raw colours live in src/design only" time="0.01"/>
          </testsuite>
        </testsuites>
        """
        ),
        encoding="utf-8",
    )
    playwright = tmp_path / "playwright.xml"
    playwright.write_text(
        textwrap.dedent(
            """\
        <testsuites id="" name="tests/e2e" tests="1" failures="0">
          <testsuite name="sign-in-isolation.spec.ts" tests="1">
            <testcase name="sign-in › a member signs in and sees only their own organization" classname="sign-in-isolation.spec.ts" time="9.1"/>
          </testsuite>
        </testsuites>
        """
        ),
        encoding="utf-8",
    )
    cases = trace.read_junit(vitest) + trace.read_junit(playwright)

    def tagged(framework, file, kind, title):
        return trace.TaggedTest(framework, file, 1, kind, title, None, ["US-001/C10"], False)

    studio = "apps/studio/src/design/contrast.test.ts"
    tests = [
        tagged("vitest", studio, "test", "ink on paper meets its threshold"),
        tagged("vitest", studio, "test", "%s meets its threshold"),
        tagged("vitest", studio, "group", "contrast"),
        tagged("vitest", studio, "test", "raw colours live in src/design only"),
        tagged("vitest", studio, "test", "paper meets its threshold"),
        tagged(
            "playwright",
            "tests/e2e/sign-in-isolation.spec.ts",
            "test",
            "a member signs in and sees only their own organization",
        ),
        tagged(
            "playwright",
            "tests/screenshots/sign-in-isolation.spec.ts",
            "file",
            "tests/screenshots/sign-in-isolation.spec.ts",
        ),
    ]
    trace.apply_results(tests, cases)
    assert [(t.status, t.matched) for t in tests] == [
        ("passed", 1),
        ("failed", 2),
        ("failed", 2),
        ("passed", 1),
        ("not run", 0),
        ("passed", 1),
        ("not run", 0),
    ]


def test_a_title_that_holds_the_separator_of_playwright_is_matched() -> None:
    # A title may hold "›" as text (a menu path). The reader turns "›" into " > " in the JUnit
    # name, so the title is read the same way, in vitest and in Playwright results.
    vitest = trace.TestCase(
        "src/workspaces/workspaces.test.tsx",
        "Workspaces (B-02) > offers New with Meaning › Ontology, which opens New ontology",
        "passed",
        None,
    )
    playwright = trace.TestCase("menus.spec.ts", "menus › opens Meaning › Ontology from New", "passed", None)
    tests = [
        trace.TaggedTest(
            "vitest",
            "apps/studio/src/workspaces/workspaces.test.tsx",
            1,
            "test",
            "offers New with Meaning › Ontology, which opens New ontology",
            None,
            ["US-025/C4"],
            False,
        ),
        trace.TaggedTest(
            "playwright",
            "tests/e2e/menus.spec.ts",
            1,
            "test",
            "opens Meaning › Ontology from New",
            None,
            ["US-025/C4"],
            False,
        ),
        trace.TaggedTest(
            "vitest",
            "apps/studio/src/workspaces/workspaces.test.tsx",
            1,
            "test",
            "offers New with Meaning › Report",
            None,
            ["US-025/C4"],
            False,
        ),
    ]
    trace.apply_results(tests, [vitest, playwright])
    assert [(t.status, t.matched) for t in tests] == [("passed", 1), ("passed", 1), ("not run", 0)]


# proves: US-147/C2
def test_the_pipeline_runs_every_suite_that_holds_a_tagged_test_and_the_gate_traces_its_results() -> None:
    """The trace shows a criterion with its test only when the pipeline runs that test and keeps
    its JUnit result. Every folder that holds a tagged test is a suite a job of ci.yml or gate.yml
    runs with a JUnit report named after that folder, and the gate traces the downloaded results
    with `--gate`, after the jobs that write them."""
    tests, _ = trace.scan_sources(ROOT, trace._source_files(ROOT))

    def suite(file: str) -> str:
        parts = file.split("/")
        return parts[0] if parts[0] == "tools" else "/".join(parts[:2])

    tagged = {suite(t.file) for t in tests}
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    gate = (ROOT / ".github" / "workflows" / "gate.yml").read_text(encoding="utf-8")

    # The Python packages of the test matrix, each reported as junit_suite_name=<package>.
    matrix = set(re.findall(r'packages="\$packages\\"([\w./-]+)\\",', ci))
    assert "junit_suite_name=${{ matrix.package }}" in ci
    named = set(re.findall(r"junit_suite_name=([\w./-]+)", ci + gate))
    studio = {"apps/studio"} if re.search(r"vitest run .*--reporter=junit", ci) else set()
    e2e = set(re.findall(r"PLAYWRIGHT_JUNIT_SUITE_NAME: ([\w./-]+)", ci))
    run = matrix | named | studio | e2e
    assert sorted(tagged - run) == [], "folders whose tagged tests no job of the pipeline runs"

    trace_job = gate[gate.index("\n  trace:") : gate.index("\n  verdict:")]
    assert re.search(r"needs: \[nightly, upgrade, reference-data, reference-data-stack\]", trace_job)
    # The tools tests run inside the CI trace job itself. Their report must cross the
    # job boundary too, or the gate can never see the results for US-147.
    pattern = re.search(r"pattern: (\S+)", trace_job).group(1)
    tools_job = ci[ci.index("\n  trace:") :]
    output = re.search(r"pytest tools/tests .*?--junitxml=(\S+)", tools_job).group(1)
    uploads = [
        step for step in re.split(r"^      - ", tools_job, flags=re.MULTILINE)
        if "uses: actions/upload-artifact@" in step and "!cancelled()" in step
    ]
    assert any(
        fnmatch.fnmatchcase(name, pattern) and (output == path or output.startswith(path.rstrip("/") + "/"))
        for step in uploads
        for name in re.findall(r"^          name: (\S+)", step, flags=re.MULTILINE)
        for path in re.findall(r"^          path: (\S+)", step, flags=re.MULTILINE)
    ), f"no artifact matching {pattern} carries {output} to the gate"
    assert 'tools/trace.py --gate "$WAVE" --results junit' in trace_job


def test_the_gate_inventory_tracks_every_python_package_and_screenshot_shard() -> None:
    ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    packages = re.findall(r'packages="\$packages\\"([\w./-]+)\\",', ci)
    shards = ast.literal_eval(re.search(r"^ +shard: (\[.+\])$", ci, re.MULTILINE).group(1))
    gate = (ROOT / ".github/workflows/gate.yml").read_text(encoding="utf-8")
    uploads = set(re.findall(r"^ +name: (junit-[\w-]+)$", ci + gate, re.MULTILINE))
    assert {name.split("/")[0] for name in trace.GATE_ARTIFACTS} == uploads | {
        *(f"junit-python-{i}" for i in range(len(packages))),
        *(f"junit-screens-{shard}" for shard in shards),
    }
    assert packages and shards
    assert {name: suite for name, suite in trace.GATE_ARTIFACTS.items() if name.startswith("junit-python-")} == {
        f"junit-python-{index}/pytest.xml": package for index, package in enumerate(packages)
    }
    assert {name for name in trace.GATE_ARTIFACTS if name.startswith("junit-screens-")} == {
        f"junit-screens-{shard}/junit.xml" for shard in shards
    }


@pytest.fixture
def gate_reports(tmp_path: Path):
    return {
        tmp_path / name: [trace.TestCase("case", name, "passed", suite)]
        for name, suite in trace.GATE_ARTIFACTS.items()
    }


def test_gate_requires_each_artifact_even_when_no_tag_names_its_tests(tmp_path: Path, gate_reports) -> None:
    # Each runner writes a separate file. A passing test in another shard cannot replace it.
    reports = gate_reports
    assert trace.check_gate_artifacts(tmp_path, reports) == []
    for missing in reports:
        partial = {path: rows for path, rows in reports.items() if path != missing}
        (problem,) = trace.check_gate_artifacts(tmp_path, partial)
        assert problem.file == missing.as_posix()
        assert "missing" in problem.message


@pytest.mark.parametrize("suite", ["tests/screenshots", "tests/reference-data", "apps/api"])
def test_gate_rejects_repeated_evidence_under_another_report_name(
    tmp_path: Path, gate_reports, suite: str
) -> None:
    paths = [tmp_path / name for name, prefix in trace.GATE_ARTIFACTS.items() if prefix == suite]
    assert len(paths) >= 2
    for path in paths:
        gate_reports[path].append(trace.TestCase("case", f"other {path.parent.name}", "passed", suite))
    for target in paths:
        for original in paths:
            if target == original:
                continue
            reports = {**gate_reports, target: list(reversed(gate_reports[original]))}
            (problem,) = trace.check_gate_artifacts(tmp_path, reports)
            assert "identical test cases" in problem.message
            pair = {target.as_posix(), original.as_posix()}
            assert problem.file in pair
            (other,) = pair - {problem.file}
            assert other in problem.message


@pytest.mark.parametrize("suite", ["tests/screenshots", "tests/reference-data"])
def test_gate_requires_disjoint_partitions_even_when_each_has_unique_cases(
    tmp_path: Path, gate_reports, suite: str
) -> None:
    first, second, *_ = [tmp_path / name for name, prefix in trace.GATE_ARTIFACTS.items() if prefix == suite]
    gate_reports[first].append(trace.TestCase("file_a", "same title", "passed", suite))
    gate_reports[second].append(trace.TestCase("file_b", "same title", "passed", suite))
    assert trace.check_gate_artifacts(tmp_path, gate_reports) == []
    gate_reports[second].append(trace.TestCase("file_a", "same title", "skipped", suite))
    (problem,) = trace.check_gate_artifacts(tmp_path, gate_reports)
    assert "overlap" in problem.message


def test_gate_allows_the_upgrade_to_run_again_in_the_full_api_suite(tmp_path: Path, gate_reports) -> None:
    upgrade = tmp_path / "junit-gate-upgrade/upgrade.xml"
    gate_reports[tmp_path / "junit-python-0/pytest.xml"].extend(gate_reports[upgrade])
    assert trace.check_gate_artifacts(tmp_path, gate_reports) == []


def test_gate_requires_executed_cases_from_the_right_suite(tmp_path: Path, gate_reports) -> None:
    reports = gate_reports
    reports[tmp_path / "junit-e2e/junit.xml"].append(trace.TestCase("case", "untagged", "failed", "tests/e2e"))
    reports[tmp_path / "junit-screens-2/junit.xml"] = []
    reports[tmp_path / "junit-gate-reference-data/reference-data.xml"] = [
        trace.TestCase("case", "generation", "skipped", "tests/reference-data")
    ]
    reports[tmp_path / "junit-python-1/pytest.xml"] = reports[tmp_path / "junit-python-0/pytest.xml"]
    errors = trace.check_gate_artifacts(tmp_path, reports)
    assert {Path(p.file).parent.name for p in errors} == {
        "junit-screens-2", "junit-gate-reference-data", "junit-python-1", "junit-e2e"
    }


def test_overlapping_results_count_the_same_file_and_its_cases_once(tmp_path: Path) -> None:
    report = tmp_path / "suite.xml"
    report.write_text('<testsuite name="tools"><testcase name="one"/></testsuite>', encoding="utf-8")
    out = tmp_path / "trace"
    subprocess.run(
        [
            sys.executable, str(ROOT / "tools/trace.py"), "--report", "W0",
            "--results", ".", "--results", str(report), "--out", str(out),
        ],
        cwd=tmp_path, check=True, capture_output=True,
    )
    data = json.loads((out / "trace.json").read_text(encoding="utf-8"))
    assert len(data["results"]) == data["testcases_read"] == 1
    assert not data["problems"]


def test_gate_artifact_problems_block_the_gate_and_appear_in_its_report(tmp_path: Path) -> None:
    folder = tmp_path / "junit"
    folder.mkdir()
    malformed = folder / "junit-screens-1/junit.xml"
    malformed.parent.mkdir()
    malformed.write_text("<testsuite>", encoding="utf-8")
    out = tmp_path / "trace"
    result = subprocess.run(
        [
            sys.executable, str(ROOT / "tools/trace.py"), "--gate", "W0", "--results", str(folder),
            "--require-gate-artifacts", "--out", str(out),
        ],
        check=False, capture_output=True, text=True, encoding="utf-8",
    )
    assert result.returncode == 1, result.stderr
    report = json.loads((out / "trace.json").read_text(encoding="utf-8"))
    blocked = {item["id"] for item in report["gate"]["blocking"]}
    for name in trace.GATE_ARTIFACTS:
        assert f"{(folder / name).as_posix()}:0" in blocked
    messages = [p["message"] for p in report["problems"] if p["file"] == malformed.as_posix()]
    assert len(messages) == 1 and "not a readable JUnit XML file" in messages[0]
    assert "junit-screens-1/junit.xml" in (out / "summary.md").read_text(encoding="utf-8")


# proves: US-147/C2 NFR-PRT-04 [part]
def test_the_gate_fails_on_an_item_of_a_finished_wave_without_a_passing_test() -> None:
    def story(sid, wave, n, refs):
        return trace.Story(
            sid, sid, wave, [trace.Criterion(f"{sid}/C{i}", sid, wave, "") for i in range(1, n + 1)], refs
        )

    reqs = {
        "FR-AAA-01": trace.Requirement("FR-AAA-01", "Must", "", ["US-001"], "W0"),
        "FR-AAA-02": trace.Requirement("FR-AAA-02", "Should", "", ["US-001"], "W0"),
        "FR-AAA-03": trace.Requirement("FR-AAA-03", "Must", "", ["US-002"], "W1"),
        "FR-AAA-04": trace.Requirement("FR-AAA-04", "Later", "", [], None),
    }
    kit = trace.Kit(
        reqs,
        {
            "US-001": story("US-001", "W0", 2, ["FR-AAA-01", "FR-AAA-02"]),
            "US-002": story("US-002", "W1", 1, ["FR-AAA-03"]),
        },
    )

    def test(names, status, part=False):
        t = trace.TaggedTest("pytest", "t/test_x.py", 1, "test", "test_x", None, names, part)
        t.status = status
        return t

    def blocking(tests, problems=()):
        built = trace.build_trace(
            kit, tests, list(problems), mode="gate", wave="W0", result_files=[], testcases=0
        )
        return sorted((b["id"], b["status"]) for b in built["gate"]["blocking"])

    all_passing = [test(["US-001/C1", "US-001/C2", "FR-AAA-01"], "passed")]
    assert blocking(all_passing) == []
    assert blocking([test(["US-001/C1", "FR-AAA-01"], "passed")]) == [("US-001/C2", "no test")]
    assert blocking([test(["US-001/C1", "US-001/C2"], "passed"), test(["FR-AAA-01"], "failed")]) == [
        ("FR-AAA-01", "failing")
    ]
    assert blocking([test(["US-001/C1", "US-001/C2", "FR-AAA-01"], "not run")]) == [
        ("FR-AAA-01", "not run"),
        ("US-001/C1", "not run"),
        ("US-001/C2", "not run"),
    ]
    assert blocking([*all_passing, test(["US-001/C2"], "failed")]) == [("US-001/C2", "failing")]
    assert blocking(
        [test(["US-001/C1", "FR-AAA-01"], "passed"), test(["US-001/C2"], "passed", part=True)]
    ) == [("US-001/C2", "partial only")]
    assert blocking(all_passing, [trace.Problem("t/test_x.py", 4, "unknown criterion US-001/C9")]) == [
        ("t/test_x.py:4", "unknown criterion US-001/C9")
    ]

    report = trace.build_trace(kit, [], [], mode="report", wave="W0", result_files=[], testcases=0)
    assert [r["id"] for r in report["requirements"]] == ["FR-AAA-01", "FR-AAA-02", "FR-AAA-03"]
    assert report["summary"]["W0"]["criteria"] == {
        "total": 2,
        "with_test": 0,
        "passing": 0,
        "partial_only": 0,
        "no_test": 2,
    }


# proves: US-147/C3 NFR-PRT-04
def test_a_requirement_that_continues_in_a_later_wave_passes_a_gate_on_its_criteria_of_the_gated_waves() -> None:
    def story(sid, wave, n, refs):
        return trace.Story(
            sid, sid, wave, [trace.Criterion(f"{sid}/C{i}", sid, wave, "") for i in range(1, n + 1)], refs
        )

    reqs = {
        # Cited in W0 and in W2: its W2 part is gated at W2.
        "FR-SPN-01": trace.Requirement("FR-SPN-01", "Must", "", ["US-001", "US-003"], "W0"),
        # Cited in W0 only: it must pass whole at W0.
        "FR-ONE-01": trace.Requirement("FR-ONE-01", "Must", "", ["US-002"], "W0"),
    }
    kit = trace.Kit(
        reqs,
        {
            "US-001": story("US-001", "W0", 2, ["FR-SPN-01"]),
            "US-002": story("US-002", "W0", 1, ["FR-ONE-01"]),
            "US-003": story("US-003", "W2", 1, ["FR-SPN-01"]),
        },
    )

    def test(names, status, part=False):
        t = trace.TaggedTest("pytest", "t/test_z.py", 1, "test", f"test_{len(names)}", None, names, part)
        t.status = status
        return t

    def gate(wave, tests):
        built = trace.build_trace(kit, tests, [], mode="gate", wave=wave, result_files=[], testcases=0)
        return built, {b["id"]: b["status"] for b in built["gate"]["blocking"]}

    criteria_w0 = test(["US-001/C1", "US-001/C2", "US-002/C1"], "passed")
    one_whole = test(["FR-ONE-01"], "passed")

    # Its W0 criteria pass and a [part] test passed: it passes W0 and says where it continues.
    built, blocking = gate("W0", [criteria_w0, one_whole, test(["FR-SPN-01"], "passed", part=True)])
    assert blocking == {}
    listed = {r["id"]: r for r in built["requirements"]}
    assert listed["FR-SPN-01"]["status"] == "partial only"
    assert listed["FR-SPN-01"]["gate_status"] == "passing"
    assert listed["FR-SPN-01"]["continues_in"] == ["W2"]
    assert listed["FR-ONE-01"]["continues_in"] == []
    # "With a test" counts the evidence eligible at this gate, just as "Passing" does.
    assert built["summary"]["W0"]["requirements_must"] == {"total": 2, "with_test": 2, "passing": 2}
    summary = trace.render_markdown(built, full=False)
    assert "| FR-SPN-01 | Must | W0 | passing for W0, continues in W2 |" in summary
    assert "| FR-ONE-01 | Must | W0 | passing |" in summary

    # A criterion of the gated waves that cites it and does not pass keeps it open.
    _, blocking = gate(
        "W0", [test(["US-001/C1", "US-002/C1"], "passed"), one_whole, test(["FR-SPN-01"], "passed")]
    )
    assert blocking["FR-SPN-01"] == "criteria open (US-001/C2) for W0, continues in W2"
    assert blocking["US-001/C2"] == "no test"

    # No passing test, or a failing one, full or [part], blocks it.
    _, blocking = gate("W0", [criteria_w0, one_whole])
    assert blocking == {"FR-SPN-01": "no test for W0, continues in W2"}
    _, blocking = gate(
        "W0",
        [
            criteria_w0,
            one_whole,
            test(["FR-SPN-01"], "passed", part=True),
            test(["FR-SPN-01", "US-003/C1"], "failed", part=True),
        ],
    )
    assert blocking == {"FR-SPN-01": "failing for W0, continues in W2"}

    # A requirement cited by no later story still needs a test that proves it whole.
    _, blocking = gate(
        "W0", [criteria_w0, test(["FR-SPN-01"], "passed", part=True), test(["FR-ONE-01"], "passed", part=True)]
    )
    assert blocking == {"FR-ONE-01": "partial only"}

    # Once its last story is in the gate, it must pass whole again.
    criteria_w2 = test(["US-001/C1", "US-001/C2", "US-002/C1", "US-003/C1"], "passed")
    built, blocking = gate("W2", [criteria_w2, one_whole, test(["FR-SPN-01"], "passed", part=True)])
    assert blocking == {"FR-SPN-01": "partial only"}
    assert built["summary"]["W0"]["requirements_must"] == {"total": 2, "with_test": 1, "passing": 1}
    _, blocking = gate("W2", [criteria_w2, one_whole, test(["FR-SPN-01"], "passed")])
    assert blocking == {}


def test_the_command_writes_the_trace_and_fails_only_as_a_gate(tmp_path: Path) -> None:
    script = str(ROOT / "tools" / "trace.py")
    report = subprocess.run(
        [sys.executable, script, "--report", "W0", "--out", str(tmp_path / "r")],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert report.returncode == 0, report.stderr
    data = json.loads((tmp_path / "r" / "trace.json").read_text(encoding="utf-8"))
    assert data["mode"] == "report"
    w0_criteria = [c for c in data["criteria"] if c["wave"] == "W0"]
    assert w0_criteria
    assert len(w0_criteria) == data["summary"]["W0"]["criteria"]["total"]
    assert "## Summary by Wave" in (tmp_path / "r" / "summary.md").read_text(encoding="utf-8")
    assert "## All Acceptance Criteria" in (tmp_path / "r" / "trace.md").read_text(encoding="utf-8")

    # Without results no test has passed, so every gate is blocked.
    gate = subprocess.run(
        [sys.executable, script, "--gate", "W0", "--out", str(tmp_path / "g")],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert gate.returncode == 1
    blocked = json.loads((tmp_path / "g" / "trace.json").read_text(encoding="utf-8"))["gate"]["blocking"]
    assert any(b["id"] == "US-147/C1" for b in blocked)

    wrong = subprocess.run(
        [sys.executable, script, "--gate", "wave0"], check=False, capture_output=True, text=True
    )
    assert wrong.returncode == 2

    broken = tmp_path / "junit" / "broken.xml"
    broken.parent.mkdir()
    broken.write_text("<testsuites><testsuite>", encoding="utf-8")
    read = subprocess.run(
        [sys.executable, script, "--report", "--results", str(broken.parent), "--out", str(tmp_path / "b")],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert read.returncode == 0, read.stderr
    problems = json.loads((tmp_path / "b" / "trace.json").read_text(encoding="utf-8"))["problems"]
    assert [p["message"].split(":")[0] for p in problems if p["file"].endswith("broken.xml")] == [
        "not a readable JUnit XML file"
    ]


# proves: US-147/C3 NFR-PRT-04
def test_each_gate_checks_the_musts_of_the_waves_it_closes_and_w6_every_must_of_w0_to_w6() -> None:
    waves = [f"W{n}" for n in range(8)]
    reqs = {
        f"FR-MST-{n:02}": trace.Requirement(f"FR-MST-{n:02}", "Must", "", [f"US-{n:03}"], f"W{n}")
        for n in range(8)
    }
    reqs["FR-SHD-01"] = trace.Requirement("FR-SHD-01", "Should", "", ["US-001"], "W1")
    reqs["FR-SHD-02"] = trace.Requirement("FR-SHD-02", "Should", "", ["US-002"], "W2")
    stories = {
        f"US-{n:03}": trace.Story(f"US-{n:03}", f"US-{n:03}", w, [], [f"FR-MST-{n:02}"])
        for n, w in enumerate(waves)
    }
    kit = trace.Kit(reqs, stories)

    def test(names, status):
        t = trace.TaggedTest("pytest", "t/test_y.py", 1, "test", "test_y", None, names, False)
        t.status = status
        return t

    def gate(wave, tests):
        built = trace.build_trace(kit, tests, [], mode="gate", wave=wave, result_files=[], testcases=0)
        return built, sorted(b["id"] for b in built["gate"]["blocking"])

    _, untested_w3 = gate("W3", [])
    assert untested_w3 == ["FR-MST-00", "FR-MST-01", "FR-MST-02", "FR-MST-03"]

    _, untested_w6 = gate("W6", [])
    assert untested_w6 == [f"FR-MST-{n:02}" for n in range(7)]

    built_shoulds = test(["FR-SHD-01"], "failed")
    passing_to_w6 = [test([f"FR-MST-{n:02}" for n in range(7)], "passed"), built_shoulds]
    built, blocking = gate("W6", passing_to_w6)
    assert blocking == []
    listed = {r["id"]: r for r in built["requirements"]}
    assert listed["FR-SHD-01"]["status"] == "failing"
    assert listed["FR-SHD-01"]["tests"] == [built_shoulds.id]
    assert listed["FR-SHD-02"]["status"] == "no test"
    assert listed["FR-MST-07"]["status"] == "no test"

    _, w7 = gate("W7", passing_to_w6)
    assert w7 == ["FR-MST-07"]


# proves: US-147/C3 NFR-PRT-04
def test_gate_w6_on_the_kit_blocks_on_every_gated_requirement_of_w0_to_w6_and_no_should(kit) -> None:
    built = trace.build_trace(kit, [], [], mode="gate", wave="W6", result_files=[], testcases=0)
    blocked = {b["id"] for b in built["gate"]["blocking"]}
    gated = {
        r.id
        for r in kit.requirements.values()
        if r.priority in ("Must", "Version 1.1") and r.wave is not None and int(r.wave[1:]) <= 6
    }
    later = {
        r.id for r in kit.requirements.values() if r.priority == "Must" and r.wave and int(r.wave[1:]) > 6
    }
    shoulds = {r.id for r in kit.requirements.values() if r.priority == "Should"}

    assert {r.wave for r in kit.requirements.values() if r.id in gated} == {f"W{n}" for n in range(7)}
    assert gated <= blocked
    assert not (blocked & later)
    assert not (blocked & shoulds)
