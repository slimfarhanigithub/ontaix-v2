"""Queue residency and statement execution are distinct observations."""

import json
from pathlib import Path

import pytest

from trial import load_report as report


def slot(user: str, catalogs: list[str], start: int, end: int) -> dict:
    def instant(offset: int) -> str:
        return f"2026-12-20T08:30:01.{offset:09d}Z"

    return dict(
        user=user,
        catalogs=catalogs,
        create_time=instant(0),
        execution_start_time=instant(start),
        end_time=instant(end),
    )


def test_execution_excludes_the_queue_and_counts_both_catalogs_across_identities() -> None:
    records = [
        slot("ds-erp", ["erp"], 10, 30),
        slot("native", ["erp", "fin"], 20, 40),
        slot("ds-fin", ["fin"], 30, 50),
        slot("t001_check", ["fin"], 35, 40),
    ]
    assert report.peak(records, "create_time") == 4
    assert report.peak(records, "execution_start_time") == 3
    assert report.peaks_by_catalog(records) == {"erp": 2, "fin": 3}
    assert report.peak(records[::2], "execution_start_time") == 1
    assert report.duration_ns(records[0]) == 20


def test_a_historical_log_without_execution_starts_has_no_measured_peak() -> None:
    old = slot("native", ["erp"], 1, 3)
    del old["execution_start_time"]
    assert report.peak([old], "create_time") == 1
    assert report.peak([old], "execution_start_time") is None
    assert report.peaks_by_catalog([old]) == {"erp": None}
    assert report.duration_ns(old) is None


@pytest.mark.parametrize(
    "stamp",
    [
        "",
        "0",
        "2026-12-20T08:30:01.000000004Z",
        "2026-12-20T08:30:01.1234567890Z",
        "2026-12-20T08:30:01.000000002",
        "2026-12-20T09:30:01.000000002+00:60",
        False,
    ],
)
def test_bad_event_times_cannot_reduce_the_measured_peak(stamp: object) -> None:
    row = slot("native", ["erp"], 1, 3)
    row["execution_start_time"] = stamp
    with pytest.raises(ValueError):
        report.peak([row], "execution_start_time")


def test_zone_offset_and_zero_length_boundaries() -> None:
    row = slot("native", ["erp"], 1, 3)
    row["execution_start_time"] = "2026-12-20T09:30:01.000000003+01:00"
    assert report.duration_ns(row) == 0
    assert report.peak([row], "execution_start_time") == 0
    row["execution_start_time"] = "2026-12-20T08:30:00Z"
    with pytest.raises(ValueError):
        report.duration_ns(row)


def test_group_limit_covers_multiple_reader_names_and_federation() -> None:
    path = Path(report.__file__).parent / "trino/resource-groups.json"
    groups = json.loads(path.read_text(encoding="utf-8"))
    assert len(groups["rootGroups"]) == 1
    group = groups["rootGroups"][0]
    assert group["hardConcurrencyLimit"] == report.MAX_CONCURRENT_PER_SOURCE == 2
    assert group["maxQueued"] == 50
    assert "subGroups" not in group
    assert groups["selectors"] == [{"group": group["name"]}]


def test_loader_reports_a_shared_peak_even_when_individual_runs_look_safe() -> None:
    records = [
        slot("ds-erp", ["erp"], 10, 30),
        slot("native", ["erp", "fin"], 20, 40),
        slot("t001_check", ["erp"], 25, 38),
    ]
    for i, r in enumerate(records):
        r.update(run=f"batch{i}", state="FINISHED")
    numbers = report.summarize(records)
    assert numbers["all_logged_events_peak"] == 3
    assert numbers["peak_by_recorded_input_catalog"] == {"erp": 3, "fin": 1}
    users = numbers["by_run_and_user"]
    assert len(users) == 3 and all(user["max_running_at_once"] == 1 for user in users)
    records[-1].pop("execution_start_time")
    old = report.summarize(records)
    assert old["all_logged_events_peak"] is None
    assert old["peak_by_recorded_input_catalog"] == {"erp": None, "fin": 1}
    checker = next(row for row in old["by_run_and_user"] if row["user"] == "t001_check")
    assert checker["run_seconds_max"] is checker["over_statement_timeout"] is None
    assert checker["max_outstanding"] == 1


def test_quota_evidence_matches_predeclared_bursts_and_reference_totals() -> None:
    from trial import admission_replay as replay

    data = replay.load()
    summary = replay.audit(data)
    assert set(summary) == {"original", "shared"}
    assert summary["original"]["all_logged_events_peak"] > 2
    assert summary["original"]["peak_by_recorded_input_catalog"]["erp"] > 2
    assert summary["shared"]["all_logged_events_peak"] == 2
    assert all(n <= 2 for n in summary["shared"]["peak_by_recorded_input_catalog"].values())
    assert all(sum(r["queries"] for r in s["by_run_and_user"]) == 120 for s in summary.values())
    for side in summary.values():
        assert sum(r["physical_input_rows_total"] for r in side["by_run_and_user"]) == 960_000


@pytest.mark.parametrize(
    "case",
    [
        "plan",
        "missing",
        "group",
        "catalog",
        "duplicate",
        "queue",
        "wall",
        "order",
        "digest",
        "blocked",
        "answer",
        "reader",
        "event",
        "late",
        "image",
        "unexpected",
        "header",
        "rows",
        "duration",
        "source",
        "protocol",
        "warmup",
    ],
)
def test_admission_audit_rejects_unpaired_or_mislabelled_evidence(case: str) -> None:
    from trial import admission_replay as replay

    data = replay.load()
    runs = data["runs"]["shared"]
    events = runs[2]["events"]
    plan, read = events[0], events[6]
    if case == "plan":
        plan["value"] = 1
    elif case == "missing":
        events.pop()
    elif case == "group":
        read["group"] = ["other"]
    elif case == "catalog":
        read["catalogs"] = []
    elif case == "duplicate":
        read["id_sha256"] = plan["id_sha256"]
    elif case == "queue":
        read["queued_time"] = read["wall_time"] + 1
    elif case == "wall":
        read["wall_time"] += 0.1
    elif case == "order":
        runs.reverse()
    elif case == "digest":
        read["query_sha256"] = plan["query_sha256"]
    elif case == "blocked":
        read["state"] = "FAILED"
    elif case == "answer":
        read["value"] += 1
    elif case == "reader":
        read["reader"] = "new"
    elif case == "event":
        del read["execution_start_time"]
    elif case == "late":
        plan["end_time"] = read["end_time"]
    elif case == "image":
        data["coordinator"] = ""
    elif case == "unexpected":
        read["sql"] = "hidden"
    elif case == "header":
        read["user"] = "t001_check"
    elif case == "rows":
        read["input_rows"] = 0
    elif case == "duration":
        read["client_ns"] = True
    elif case == "source":
        read["source"] = "ds-erp"
    elif case == "protocol":
        data["files"].pop("protocol.txt")
    else:
        runs.pop(0)
    with pytest.raises(ValueError):
        replay.audit(data)


def test_completed_events_preserve_start_and_group_without_overwriting_the_original_load_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import runpy

    from trial import admission_replay, common

    assert admission_replay.passed(admission_replay.load())
    work = tmp_path / ".engine" / "logs"
    work.mkdir(parents=True)
    primary = tmp_path / "original"
    primary.mkdir()
    original = Path(common.RESULTS) / "load.json"
    baseline = original.read_bytes()
    (primary / "load.json").write_bytes(baseline)
    monkeypatch.setattr(common, "RESULTS", primary)
    monkeypatch.setattr(common, "LOGS", work)
    monkeypatch.setattr(common, "REPO", tmp_path)
    for var in ("T001_AZURE_OPENAI_BASE", "T001_AZURE_DEPLOYMENT", "T001_EMBED_BASE", "T001_RERANK_BASE"):
        monkeypatch.setenv(var, "unused")
    monkeypatch.setenv("T001_TRINO_EVENTS_FILE", str(work / "trino_queries.jsonl"))
    monkeypatch.setenv("T001_RUN_LABEL_FILE", str(work / "no-label"))
    proxy = runpy.run_path(str(Path(report.__file__).parent / "model_proxy.py"))
    archived = admission_replay.load()["runs"]["shared"][2]["events"][6:]
    for r in archived:
        proxy["_record_trino_event"](
            dict(
                metadata=dict(queryId=r["id_sha256"], queryState=r["state"]),
                context=dict(user=r["user"], source=r["source"], resourceGroupId=r["group"]),
                ioMetadata=dict(inputs=[dict(catalogName=n) for n in r["catalogs"]]),
                statistics=dict(
                    wallTime=r["wall_time"],
                    queuedTime=r["queued_time"],
                    physicalInputRows=r["input_rows"],
                    outputRows=r["output_rows"],
                ),
                createTime=r["create_time"],
                executionStartTime=r["execution_start_time"],
                endTime=r["end_time"],
            )
        )
    saved = [
        json.loads(line) for line in (work / "trino_queries.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert all(r["resource_group"] == ["trial"] for r in saved)
    report.main()
    assert (primary / "load.json").read_bytes() == baseline
    result = json.loads((tmp_path / ".engine/partial/load.json").read_text(encoding="utf-8"))
    assert result["peak_by_recorded_input_catalog"] == {"erp": 2}
    assert result["by_run_and_user"][0]["max_outstanding"] == 6


def test_separate_generated_key_counts_support_the_arithmetic_reference() -> None:
    import hashlib

    from trial import admission_replay, admission_run

    content = (admission_replay.ROOT / "reference.json").read_text(encoding="utf-8")
    assert (
        hashlib.sha256(content.encode()).hexdigest()
        == "a43b1bff1ec0bafd38a975462f514dd75c248af67556f756f331770c00d979c4"
    )
    records = json.loads(content)
    assert len(records) == 4
    totals = {}
    for i, catalog in enumerate(("erp", "fin")):
        sql = (
            f"SELECT orderkey - 4 * (orderkey / 4) AS bucket, count(*) FROM {catalog}.tiny.orders "
            "GROUP BY 1 ORDER BY 1"
        )
        plan, read = records[2 * i : 2 * i + 2]
        for row, stmt in ((plan, "EXPLAIN (TYPE VALIDATE) " + sql), (read, sql)):
            assert row["query_sha256"] == hashlib.sha256(stmt.encode()).hexdigest()
            assert row["user"] == "ds-" + catalog and row["catalog"] == catalog
            assert row["group"] == ["trial"] and row["state"] == "FINISHED"
            assert report.instant_ns(row["end"]) > report.instant_ns(row["start"])
        assert report.instant_ns(plan["end"]) <= report.instant_ns(read["start"])
        assert plan["plan"] is True and plan["result"][0][0] is True and plan["input_rows"] == 0
        assert read["plan"] is False and read["input_rows"] == 15000
        assert all(type(value) is int for pair in read["result"] for value in pair)
        assert read["result"] == [[j, 3750] for j in range(4)]
        totals[catalog] = sum(n * ((k + b) % 31) for b, n in read["result"] for k in range(1, 769))
    assert admission_run.expected("erp") == totals["erp"]
    assert admission_run.expected("fin") == 3 * totals["fin"]
    assert admission_run.expected("both") == totals["erp"] + 3 * totals["fin"]
