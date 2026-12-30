"""The report of trial T-001 against the result files of its runs.

The report and its result files are committed under `docs/trials/`. The test reads both and
checks that every criterion carries its measure, its verdict and the run that measured it, that
each figure of the summary equals its result file, and that a failed criterion leads to the
owner's choice between the three options with the advice of the team.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from statistics import median
from typing import Any

TRIALS = Path(__file__).resolve().parents[3] / "docs" / "trials"
REPORT = TRIALS / "T-001-engine.md"
RESULTS = TRIALS / "T-001"
CRITERIA = ("1. Discovery", "2. Drafting", "3. Federation", "4. Load", "5. Confinement")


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


# proves: US-141/C1 US-141/C2
def test_discovery_verdict_checks_all_four_parts_of_p1_for_both_engines() -> None:
    _, threshold, nvidia, native, verdict = _summary()["1. Discovery"]
    for measure in ("90% of concept bindings", "85% of property bindings", "85% precision", "exact count"):
        assert measure in threshold
    failures = {}
    for engine, cell in (("nvidia", nvidia), ("native", native)):
        result = _result(f"discovery-{engine}.json")
        scores = result["scores"]
        for label, key in (
            ("concepts", "concepts"),
            ("properties", "properties"),
            ("joins", "relationships"),
        ):
            assert f"{label} {scores[key]['found']} of {scores[key]['planted']}" in cell, (engine, label)

        # Only the named concepts and properties have measured proposal precision.
        rows = scores["rows"]["concepts"] + scores["rows"]["properties"]
        proposed = [
            (r["expected"], candidate)
            for r in rows
            for candidate in r.get("proposals", [r["proposed"]])
            if candidate is not None
        ]
        correct = sum(actual == expected for expected, actual in proposed)
        assert len(proposed) == sum(group["proposed"] for group in scores["precision"].values())
        assert correct == sum(group["correct"] for group in scores["precision"].values())
        assert f"precision {correct} of {len(proposed)} ({correct / len(proposed):.1%})" in cell
        defects = result["defects"]
        assert all(d["reported_with_exact_count"] == (d["planted_count"] in d["reported"]) for d in defects)
        exact = sum(d["reported_with_exact_count"] for d in defects)
        if engine == "native":
            missed = [d["defect"] for d in defects if not d["reported_with_exact_count"]]
            assert missed == ["mismatched_join_types"]
        assert f"defects {exact} of {len(defects)}" in cell, engine

        concepts, properties = scores["concepts"], scores["properties"]
        checks = {
            "concepts": concepts["found"] * 100 >= 90 * concepts["planted"],
            "properties": properties["found"] * 100 >= 85 * properties["planted"],
            "precision": correct * 100 >= 85 * len(proposed),
            "defects": exact == len(defects),
        }
        failures[engine] = {check for check, passed in checks.items() if not passed}
    assert failures == {
        "nvidia": {"concepts", "properties", "precision", "defects"},
        "native": {"defects"},
    }
    assert verdict == "**Fails** for both engines"


# proves: US-141/C1
def test_the_figures_of_the_summary_are_those_of_the_result_files() -> None:
    summary = _summary()
    for engine, cell in (("nvidia", summary["2. Drafting"][2]), ("native", summary["2. Drafting"][3])):
        drafting = _result(f"drafting-{engine}.json")
        assert drafting["correct"] == sum(1 for r in drafting["rows"] if r["correct"])
        assert f"{drafting['correct']} of {drafting['questions']} correct" in cell, engine
        assert f"{drafting['drafts_outside_release_catalog']} drafts outside the release catalog" in cell
        gaps = [r for r in drafting["rows"] if r["kind"] == "refuse"]
        refused = sum(
            bool(r.get("refused") and r.get("missing")) and not r.get("run_error") and r["sql"] is None
            for r in gaps
        )
        assert f"{refused} of {len(gaps)} refusals" in cell
        for row in gaps:
            if row.get("run_error") and row.get("figure") is None:
                assert f"{row['id']} returned no figure" in _section(_report(), "Criteria")
    spend = _result("spend.json")["eur_total"]
    assert f"**EUR {spend:.2f}** measured" in _report()


# proves: US-141/C2
def test_a_failed_criterion_goes_to_the_owner_with_the_three_options_and_the_advice_of_the_team() -> None:
    summary = _summary()
    drafting_fails = _result("drafting-nvidia.json")["correct"] <= _result("drafting-native.json")["correct"]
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
    digests = set()
    for kind in ("discovery", "drafting"):
        native, nvidia = _result(f"{kind}-native.json"), _result(f"{kind}-nvidia.json")
        assert native["engine"] == "native" and nvidia["engine"] == "nvidia-auto-ontology"
        assert native["truth_data_sha256"] == nvidia["truth_data_sha256"], f"{kind} scored on other data"
        assert native["rescored"] and nvidia["rescored"]
        digests.add(native["truth_data_sha256"])
    (digest,) = digests
    assert f"`{digest}`" in _section(_report(), "Setup")
    assert f"`{digest[:8]}…`" in _section(_report(), "Runs")
    fields = ("id", "question", "kind", "origin", "expected")
    native_rows = _result("drafting-native.json")["rows"]
    nvidia_rows = _result("drafting-nvidia.json")["rows"]
    assert len({row["id"] for row in native_rows}) == len(native_rows)
    assert [tuple(row[k] for k in fields) for row in native_rows] == [
        tuple(row[k] for k in fields) for row in nvidia_rows
    ]


# proves: US-141/C1 US-141/C3
def test_native_discovery_queries_are_distinct_from_drafted_answers() -> None:
    (discovery,) = [
        r
        for r in _result("load.json")["by_run_and_user"]
        if r["run"] == "discovery-native" and r["user"] == "native"
    ]
    rows = _result("drafting-native.json")["rows"]
    assert all(r["executed_by_engine"] is False for r in rows)
    drafts = sum(bool(r["sql"]) for r in rows)
    summary = _summary()
    decision = _section(_report(), "Decision")
    for text in (summary["4. Load"][3], decision):
        assert f"{discovery['queries']} queries" in text
    for text in (summary["5. Confinement"][3], decision):
        assert f"executed none of its {drafts} SQL drafts" in text


# proves: US-141/C1 US-141/C3 [part]
def test_hybrid_replay_keeps_the_controls_and_post_hoc_review_separate() -> None:
    replay = _result("hybrid/replay.json")
    text = _section(_report(), "Hybrid replay")
    assert replay["run"] == "hybrid-replay"
    assert re.fullmatch(r"[a-f0-9]{40}", replay["commit"]) and replay["at"][:10] in text
    assert "T-001/hybrid/replay.json" in text
    for engine in ("native", "nvidia"):
        for kind in ("discovery", "drafting"):
            original = _result(f"{kind}-{engine}.json")
            assert original["truth_data_sha256"] == replay["truth_data_sha256"]
            if kind == "discovery":
                assert original["scope_tables"] == replay["tables"]

    rows = _table(text)
    assert len(rows) == 3
    for row, name in zip(rows, ("nvidia_verified", "hybrid", "native_verified"), strict=True):
        measurements = replay[name]
        cells = [
            f"{measurements[key]['found']}/{measurements[key]['planted']}"
            for key in ("concepts", "properties", "relationships")
        ]
        precision = measurements["precision"].values()
        correct = sum(p["correct"] for p in precision)
        proposed = sum(p["proposed"] for p in precision)
        exact = sum(d["planted_count"] in d["reported"] for d in measurements["defects"])
        assert exact == measurements["exact"]
        assert row[1:] == [*cells, f"{correct}/{proposed}", f"{exact}/{len(measurements['defects'])}"]

    primary = replay["drafting"]
    observed = {r["id"]: r for r in primary["rows"]}
    reference = {r["id"]: r for r in _result("drafting-native.json")["rows"]}
    assert len(observed) == len(primary["rows"]) == primary["questions"]
    assert observed.keys() == reference.keys()
    for key, row in observed.items():
        assert row["correct"] == reference[key]["correct"]
        assert bool(row["missing"]) == (row["figure"] is None)
    assert primary["correct"] == sum(row["correct"] for row in observed.values())
    assert f"**{primary['correct']}/{primary['questions']}**" in text
    assert f"{replay['properties_from_nvidia']} properties" in text
    assert len(replay["changed_from_native"]) == (
        replay["native_verified"]["properties"]["found"] - replay["hybrid"]["properties"]["found"]
    )
    for alternate in replay["event_review"]["alternatives"]:
        assert observed[alternate["id"]]["missing"]
        assert alternate["correct"] and alternate["figure"] == reference[alternate["id"]]["expected"]
        assert alternate["figure"] in text


def test_join_verification_repeats_the_same_trial_with_one_statement_per_probe() -> None:
    report = _section(_report(), "Join verification")
    original, measured = _result("hybrid/replay.json"), _result("hybrid/join-checks.json")
    assert measured["at"][:10] in report and measured["commit"][:7] in report
    assert "T-001/hybrid/join-checks.json" in report
    for field in ("truth_data_sha256", "catalogs", "tables", "changed_from_native"):
        assert original[field] == measured[field]

    rows = _table(report)
    groups = [
        ("hybrid", "hybrid_join_checks"),
        ("native_verified", "native_control"),
        ("nvidia_verified", "nvidia_control"),
    ]
    removed = 0
    for row, (group, key) in zip(rows, groups, strict=True):
        result = measured[group]
        assert original[group] == result
        before, after = original["statements"][key], measured["statements"][key]
        assert before == 3 * after and after > 0
        removed += before - after
        assert row[1:] == [str(before), str(after), f"{result['exact']}/{len(result['defects'])}"]
    assert f"{removed} metadata requests" in report
    for key in ("metadata_and_profiles", "hybrid_plans_and_reads", "event_plans_and_reads"):
        assert original["statements"][key] == measured["statements"][key]
    for group, field in (("drafting", "rows"), ("event_review", "alternatives")):
        for first, new in zip(original[group][field], measured[group][field], strict=True):
            assert new == {**first, "plan_validated": True if first["figure"] is not None else None}


def test_join_verification_reports_all_catalog_pairs_and_generated_relations() -> None:
    from trial.check_join_profiles import cases

    measured = _result("hybrid/join-checks.json")
    extra = measured["additional_checks"]
    access = extra["catalog_access"]
    catalogs = measured["catalogs"]
    assert set(access["tables"]) == set(catalogs)
    reads = access["catalog_reads"]
    assert len(reads) == len(catalogs) ** 2
    assert {(r["identity"], r["target"]): r["result"] for r in reads} == {
        (a, b): "allowed" if a == b else "denied" for a in catalogs for b in catalogs
    }
    assert extra["generated_join_profiles"] == {case.name: case.expected.model_dump() for case in cases()}


def test_join_evidence_matches_the_independent_counts_without_replacing_the_archived_replay() -> None:
    report = _result("hybrid/target-checks.json")
    original = _result("hybrid/replay.json")
    comparison = _result("hybrid/property-checks.json")["archive"]
    assert report["truth_data_sha256"] == original["truth_data_sha256"]
    assert report["tables"] == original["tables"] and report["catalogs"] == original["catalogs"]
    assert report["property_sources"] == comparison["origins"]
    assert len(report["properties_for_review"]) == report["property_sources"]["review"]
    assert report["event_review"]["alternatives"] == [] and original["event_review"]["alternatives"]
    assert report["drafting"]["correct"] == original["drafting"]["correct"]
    for row, old in zip(report["drafting"]["rows"], original["drafting"]["rows"], strict=True):
        assert all(row[k] == v for k, v in old.items())
        if row["figure"] is not None:
            assert row["plan_validated"] is True

    controls = report["additional_checks"]["reference"]
    assert controls["plans_and_reads"] == 4
    endpoints = {
        "orphan_invoice_lines": ("fin", "dbo", "invoice", "invoice_id"),
        "mismatched_join_types": ("erp", "purchasing", "po_header", "po_id"),
    }
    assert set(controls["checks"]) == endpoints.keys()
    for name in ("hybrid", "native_verified", "nvidia_verified"):
        scored = report[name]
        assert scored["exact"] == sum(d["reported_with_exact_count"] for d in scored["defects"])
        measurements = {d["defect"]: d for d in scored["defects"]}
        for kind, ref in controls["checks"].items():
            defect = measurements[kind]
            assert defect["reported_with_exact_count"]
            assert ref["total"] == ref["matched"] + ref["missing"]
            expected = ref["missing"] if kind == "orphan_invoice_lines" else ref["total"]
            assert defect["reported"] == [defect["planted_count"]] == [expected]
            (target,) = defect["targets"]
            table = target["table"]
            assert (table["source"], table["schema_name"], table["table"], target["column"]) == endpoints[
                kind
            ]
            assert target["matched"] == ref["matched"]
            assert target["missing_targets"] == ref["missing_targets"]
    prior = _result("hybrid/join-checks.json")
    for field in ("catalog_access", "generated_join_profiles"):
        assert report["additional_checks"][field] == prior["additional_checks"][field]
    for key, count in report["statements"].items():
        if key != "event_plans_and_reads":
            assert count == prior["statements"][key]
    assert report["statements"]["event_plans_and_reads"] == 0


def test_frozen_join_comparison_preserves_each_control_and_draft() -> None:
    report = _result("hybrid/shared-joins.json")
    prior = _result("hybrid/target-checks.json")
    for field in ("catalogs", "tables", "truth_data_sha256"):
        assert report[field] == prior[field]
    runs = report["runs"]
    baseline, direct, frozen = runs["baseline"], runs["direct"], runs["frozen"]
    assert baseline["statements"] == direct["statements"] == prior["statements"]
    expected = [[r["id"], r["engine"], r["correct"], r["figure"]] for r in prior["drafting"]["rows"]]
    assert len(expected) == 15
    for run in (baseline, direct, frozen):
        assert run["drafts"] == expected
        assert run["join_count_sha256"] == baseline["join_count_sha256"]
        assert run["verification_sha256"] == baseline["verification_sha256"]
        assert len(run["verification_sha256"]) == 3
        for key in ("metadata_and_profiles", "hybrid_plans_and_reads", "event_plans_and_reads"):
            assert run["statements"][key] == prior["statements"][key]
    for run, shared in ((direct, False), (frozen, True)):
        assert run["join_probes"]["frozen"] is shared
        for arm, field in (
            ("hybrid", "hybrid_join_checks"),
            ("native", "native_control"),
            ("nvidia", "nvidia_control"),
        ):
            probe = run["join_probes"]["controls"][arm]
            assert probe["requests"] == prior["statements"][field]
            assert probe["submitted"] == run["statements"][field]
            assert probe["reused"] + probe["submitted"] == probe["requests"]
    assert sum(direct["statements"].values()) == 243
    assert sum(frozen["statements"].values()) == 212


def test_bounded_profile_measurements_match_the_trial_table() -> None:
    _check_measurements("requests.csv", "#### Three database catalogs, experimental")
    _check_measurements("selected.csv", "#### Selected configuration for two catalogs")


def _check_measurements(filename: str, heading: str) -> None:
    with (RESULTS / "profiling" / filename).open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    questions = [row["id"] for row in _result("drafting-native.json")["rows"]]
    assert len(rows) == len(questions) * 2
    for i, question in enumerate(questions):
        pair = rows[2 * i : 2 * i + 2]
        assert [r["question"] for r in pair] == [question, question]
        assert [r["reader"] for r in pair] == (
            ["baseline", "bounded"] if i % 2 == 0 else ["bounded", "baseline"]
        )
    grouped = [[row for row in rows if row["reader"] == name] for name in ("baseline", "bounded")]
    measured = []
    for group in grouped:
        counts = [int(row["statements"]) for row in group]
        assert len(set(counts)) == 1
        measured.append(
            [
                str(counts[0]),
                str(sum(counts)),
                f"{median(float(r['profile_client_ms']) for r in group) / 1000:.3f} s",
                f"{sum(int(r['trino_cpu_ms']) for r in group):,} ms",
                f"{median(int(r['processed_rows']) for r in group):,}",
                f"{median(int(r['physical_input_bytes']) for r in group):,} bytes",
                f"{max(int(r['max_statement_memory_bytes']) for r in group):,} bytes",
                f"{max(float(r['max_profile_client_seconds']) for r in group):.3f} s",
            ]
        )
    section = _report().split(heading + "\n", 1)[1].split("\n##", 1)[0]
    assert [row[1:] for row in _table(section)] == [list(values) for values in zip(*measured, strict=True)]
