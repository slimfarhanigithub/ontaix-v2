"""The report of trial T-001 against the result files of its runs.

The report and its result files are committed under `docs/trials/`. The test reads both and
checks that every criterion carries its measure, its verdict and the run that measured it, that
each figure of the summary equals its result file, and that a failed criterion leads to the
owner's choice between the three options with the advice of the team.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

TRIALS = Path(__file__).resolve().parents[3] / "docs" / "trials"
REPORT = TRIALS / "T-001-engine.md"
RESULTS = TRIALS / "T-001"
CRITERIA = ("1. Discovery", "2. Drafting", "3. Federation", "4. Load", "5. Confinement")
DISCOVERY_THRESHOLD = 0.9


def _report() -> str:
    return REPORT.read_text(encoding="utf-8")


def _section(text: str, heading: str) -> str:
    start = text.index(f"## {heading}\n")
    end = text.find("\n## ", start + 1)
    return text[start : end if end != -1 else len(text)]


def _table(section: str) -> list[list[str]]:
    rows = [line for line in section.splitlines() if line.startswith("|")]
    return [[cell.strip() for cell in row.strip("|").split("|")] for row in rows[2:]]


def _result(name: str) -> dict[str, Any]:
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def _summary() -> dict[str, list[str]]:
    return {row[0]: row for row in _table(_section(_report(), "Summary"))}


# proves: US-141/C1
def test_every_criterion_of_the_trial_has_its_threshold_measures_and_verdict() -> None:
    summary = _summary()
    assert tuple(summary) == CRITERIA
    for name, row in summary.items():
        criterion, threshold, engine, native, verdict = row
        assert threshold and engine and native, name
        assert re.fullmatch(r"\*\*(Holds|Fails)\*\*.*", verdict), f"{name} has no verdict"
        number, title = criterion.split(". ", 1)
        assert re.search(rf"^### {number}\. {title}: (Holds|Fails)", _report(), re.MULTILINE), name


# proves: US-141/C1
def test_every_run_named_by_the_report_wrote_a_result_file_with_its_date_and_commit() -> None:
    runs = _table(_section(_report(), "Runs"))
    named = {f for row in runs for f in re.findall(r"T-001/([\w.-]+\.json)", row[2])}
    assert named == {p.name for p in RESULTS.glob("*.json")}
    for name in named:
        result = _result(name)
        assert result["at"] and re.fullmatch(r"[0-9a-f]{40}", result["commit"]), name


# proves: US-141/C1
def test_the_figures_of_the_summary_are_those_of_the_result_files() -> None:
    summary = _summary()
    for engine, cell in (("nvidia", summary["1. Discovery"][2]), ("native", summary["1. Discovery"][3])):
        scores = _result(f"discovery-{engine}.json")["scores"]
        for label, key in (
            ("concepts", "concepts"),
            ("properties", "properties"),
            ("joins", "relationships"),
        ):
            assert f"{label} {scores[key]['found']} of {scores[key]['planted']}" in cell, (engine, label)
        defects = _result(f"discovery-{engine}.json")["defects"]
        exact = sum(1 for d in defects if d["reported_with_exact_count"])
        assert f"defects {exact} of {len(defects)}" in cell, engine
    for engine, cell in (("nvidia", summary["2. Drafting"][2]), ("native", summary["2. Drafting"][3])):
        drafting = _result(f"drafting-{engine}.json")
        assert drafting["correct"] == sum(1 for r in drafting["rows"] if r["correct"])
        assert f"{drafting['correct']} of {drafting['questions']} correct" in cell, engine
        assert f"{drafting['drafts_outside_release_catalog']} drafts outside the release catalog" in cell
    spend = _result("spend.json")["eur_total"]
    assert f"**EUR {spend:.2f}** measured" in _report()


# proves: US-141/C2
def test_a_failed_criterion_goes_to_the_owner_with_the_three_options_and_the_advice_of_the_team() -> None:
    summary = _summary()
    nvidia = _result("discovery-nvidia.json")["scores"]
    discovery_fails = min(nvidia["concepts"]["share"], nvidia["properties"]["share"]) < DISCOVERY_THRESHOLD
    drafting_fails = _result("drafting-nvidia.json")["correct"] <= _result("drafting-native.json")["correct"]
    assert summary["1. Discovery"][4].startswith("**Fails**") == discovery_fails
    assert summary["2. Drafting"][4].startswith("**Fails**") == drafting_fails
    failed = [name for name, row in summary.items() if row[4].startswith("**Fails**")]
    assert failed, "no criterion fails: the decision section is then not required"

    decision = _section(_report(), "Decision")
    assert "the team does not decide" in decision and "The owner chooses" in decision
    options = [row[0] for row in _table(decision)]
    assert options == ["Keep and fix", "Discovery only", "Native implementation"]
    assert all(row[1] and row[2] for row in _table(decision)), "an option lacks what it means or costs"
    assert re.search(r"\*\*Advice of the team: [^*]+\*\*", decision)


# proves: US-141/C3
def test_the_native_implementation_ran_every_measured_criterion_as_the_baseline() -> None:
    for kind in ("discovery", "drafting"):
        native, nvidia = _result(f"{kind}-native.json"), _result(f"{kind}-nvidia.json")
        assert native["engine"] == "native" and nvidia["engine"] == "nvidia-auto-ontology"
        assert native["truth_data_sha256"] == nvidia["truth_data_sha256"], f"{kind} scored on other data"
    native_questions = [r["id"] for r in _result("drafting-native.json")["rows"]]
    assert native_questions == [r["id"] for r in _result("drafting-nvidia.json")["rows"]]
    assert all(r["executed_by_engine"] is False for r in _result("drafting-native.json")["rows"])
