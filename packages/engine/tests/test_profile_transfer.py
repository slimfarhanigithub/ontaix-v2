"""Checks on frequency queries for the service desk study."""

from collections import Counter

import pytest

from trial import profile_transfer as study
from trial.ticket_reference import SIZES, reference


def test_independent_inputs_include_ambiguous_values_and_wide_integers() -> None:
    for size in SIZES:
        groups = reference(size)
        assert all(1 < len(g) <= 12 and sum(v for _, v in g) < size for g in groups)
        assert {"Open", "open", " Open", "Open "} <= set(dict(groups[5]))
        assert {"", " ", "東京", "O'Brien"} <= set(dict(groups[7]))
        assert "9223372036854775807" in dict(groups[1])


def test_schedule_is_balanced_and_all_three_methods_share_references() -> None:
    jobs = study.schedule()
    assert Counter(j["kind"] for j in jobs) == {"inventory": 6, "warm": 6, "timed": 360, "stale": 6}
    for size in SIZES:
        for db in study.SOURCES:
            for shape in study.SHAPES:
                cell = [
                    j
                    for j in jobs
                    if j["kind"] == "timed" and (j["source"], j["size"], j["shape"]) == (db, size, shape)
                ]
                width = 3 if shape in ("mixed", "all") else 2
                assert len(cell) == 6 * width
                for i in range(width):
                    assert set(Counter(j["arm"] for j in cell[i::width]).values()) == {6 // width}
                assert len({j["sql"] for j in cell}) == width
                assert all(j["rows"] == cell[0]["rows"] for j in cell)
                for j in cell:
                    scans = {"grouped": 1, "split": 3, "current": len(study.SHAPES[shape])}
                    assert j["sql"].count("FROM " + study.qualified(db, size)) == scans[j["arm"]]


def test_stale_counts_withhold_only_the_changed_groups() -> None:
    for job in study.schedule():
        if job["kind"] == "stale":
            assert {r[0] for r in job["rows"]} == {
                "agent_id",
                "office",
                "queue",
                "priority",
                "status",
                "channel",
            }
            assert all(name in job["sql"] for name in ("desk_id", "note"))
    with pytest.raises(ValueError):
        study.qualified("erp", 21)
    with pytest.raises(ValueError):
        study.qualified("external", 521)


def test_transfer_meter_counts_both_directions_and_never_charges_an_idle_source() -> None:
    import socket
    import threading

    from trial.transfer_stream import Streams

    meter = Streams()
    left, client = socket.socketpair()
    right, backend = socket.socketpair()
    with left, client, right, backend:
        for sock in (client, backend):
            sock.settimeout(5)
        thread = threading.Thread(target=meter.forward, args=("erp", left, right), daemon=True)
        thread.start()
        for sender, destination, n in ((client, backend, 512), (backend, client, 65537)):
            message = b"x" * n
            sender.sendall(message)
            sender.shutdown(socket.SHUT_WR)
            received = destination.makefile("rb")
            with received:
                assert received.read() == message
        thread.join(5)
        assert not thread.is_alive()
        assert meter.snapshot() == {"erp": [512, 65537, 0, 0, 0], "wms": [0] * 5}
        meter.errors = 1
        with pytest.raises(ValueError):
            meter.snapshot()


def test_meter_waits_for_both_sides_and_records_closed_peers() -> None:
    import socket

    from trial.transfer_stream import Streams

    meter = Streams()
    meter.active = 1
    with pytest.raises(ValueError):
        meter.snapshot(timeout=0)
    meter.active = 0
    left, client = socket.socketpair()
    right, backend = socket.socketpair()
    with left, client, right, backend:
        client.sendall(b"1" * 128)
        client.shutdown(socket.SHUT_WR)
        right.shutdown(socket.SHUT_WR)
        backend.shutdown(socket.SHUT_WR)
        meter.forward("wms", left, right)
    totals = meter.snapshot()
    assert totals["wms"][:2] == [128, 0]
    assert totals["wms"][2] == 128
    assert totals["erp"] == [0] * 5


def test_only_count_with_a_group_in_the_source_query_predicts_pushdown() -> None:
    from trial.transfer_reader import pushed, scans

    pg = (
        'erp:Query[SELECT "desk_id", count(*) AS "_k" FROM '
        '"postgres"."dispatch"."profile_521" GROUP BY "desk_id"] columns=[desk_id:bigint:int8]'
    )
    my = (
        "wms:Query[SELECT `agent_id`, count(*) AS `_k` FROM "
        "`dispatch`.`profile_521` GROUP BY `agent_id`] columns=[agent_id:bigint:BIGINT]"
    )
    assert pushed([pg]) == ["desk_id"]
    assert pushed([my]) == ["agent_id"]
    assert pushed(["erp:dispatch.profile_521 columns=[desk_id:bigint:int8]"]) == []
    assert pushed([pg.replace("count(*)", "max(desk_id)")]) == []
    assert pushed([my.replace(" GROUP BY `agent_id`", "")]) == []
    leaf = {"name": "TableScan", "descriptor": {"table": pg}, "children": []}
    tree = {
        "0": {"name": "Output", "children": [leaf], "outputs": [{"name": "n", "type": "bigint"}], "id": "4"}
    }
    assert scans(tree, "erp") == [pg]
    with pytest.raises(ValueError):
        scans(tree, "wms")
    with pytest.raises(ValueError):
        scans({"0": dict(tree["0"], children=[])}, "erp")


def test_a_mixed_or_reversed_transfer_cannot_be_charged_to_one_source() -> None:
    from trial.transfer_reader import difference

    before = {"erp": [8, 8, 0, 0, 1], "wms": [0] * 5}
    after = {"erp": [11, 19, 0, 0, 2], "wms": [0] * 5}
    assert difference(before, after, "erp") == [3, 11, 0, 0, 1]
    with pytest.raises(ValueError):
        difference(after, before, "erp")
    with pytest.raises(ValueError):
        difference(before, dict(after, wms=[1, 1, 0, 0, 1]), "erp")


def test_all_descriptors_against_source_steps_and_independent_references() -> None:
    from trial import transfer_score as score

    records = score.audit(score.load())
    assert len(records) == 378
    assert len({r["event"] for r in records}) == 378
    assert all(r["missed"] == r["spurious"] == [] for r in records)
    for r in records:
        if r["arm"] == "split":
            assert r["actual"] == ["agent_id", "desk_id"]
            assert r["work"] == 3
    comparison = score.compare(records)
    assert len(comparison) == 36
    assert all(c["pairs"] == 6 and 0 <= c["wins"] <= 6 for c in comparison)
    assert sum(r["work"] for r in records) == 1134
    assert sum(len(r["actual"]) for r in records) == 376
    assert sum(c["passed"] for c in comparison if c["arm"] == "grouped") == 9
    assert sum(c["passed"] for c in comparison if c["arm"] == "split") == 5
    assert all(c["passed"] == c["conservative"] for c in comparison)
    assert {
        (shape, arm)
        for shape in study.SHAPES
        for arm in study.ARMS[1:]
        if score.qualifies(comparison, shape, arm)
    } == {("all", "grouped"), ("all", "split")}
    large = [r for r in records if r["kind"] == "timed" and r["shape"] == "all" and r["size"] in SIZES[1:]]
    totals = [score.summary([r for r in large if r["arm"] == arm]) for arm in study.ARMS]
    assert [r["traffic"] for r in totals] == [65970624, 54655554, 43315476]
    assert [r["work"] for r in totals] == [192, 24, 72]


@pytest.mark.parametrize(
    "change", ["tag", "user", "id", "cost", "memory", "traffic", "extra", "count", "label", "source", "plan"]
)
def test_audit_rejects_mismatched_trials(change: str) -> None:
    from trial import transfer_score as score

    data = score.load()
    read = data[20]
    if change == "tag":
        read["tags"].pop()
    elif change == "user":
        read["user"] = "t001_setup"
    elif change == "id":
        read["event"] = data[0]["event"]
    elif change == "cost":
        read["ns"] = True
    elif change == "memory":
        read["memory"] = -1
    elif change == "traffic":
        read["stream"][1] = -1
    elif change == "count":
        read["rows"][0][2] += 1
    elif change == "label":
        read["rows"][0][1] += " "
    elif change == "source":
        read["tags"][0]["source"] = "wms"
    elif change == "plan":
        data[19]["tables"] = []
    else:
        data.extend(data[:3])
    with pytest.raises(ValueError):
        score.audit(data)


def test_decision_is_per_projection_and_robust_to_ambiguous_writes() -> None:
    from trial import transfer_score as score

    base = dict(work=20, total=800, traffic=500, memory=6000, uncertain=0)
    candidate = dict(work=10, total=760, traffic=500, memory=6000, uncertain=0)
    assert score.passes(base, candidate, 4)
    assert not score.passes(base, candidate, 3)
    for change in (dict(work=20), dict(total=800), dict(traffic=501), dict(memory=6001)):
        assert not score.passes(base, dict(candidate, **change), 6)
    assert not score.passes(dict(base, uncertain=1), candidate, 6, conservative=True)
    records = [
        dict(source=d, size=n, shape="mixed", arm="split", passed=True) for d in study.SOURCES for n in SIZES
    ]
    assert score.qualifies(records, "mixed", "split")
    assert not score.qualifies(records, "all", "split")
    records[-1]["passed"] = False
    assert not score.qualifies(records, "mixed", "split")


def test_only_tagged_data_statements_receive_source_credit() -> None:
    from trial.postgres_load import _sha

    queryid = "20261220_140500_00002_qc9cu"
    step = (
        'SELECT "desk_id", count(*) FROM "dispatch"."profile_521" GROUP BY "desk_id" '
        f"/*profile-id-{queryid}*/"
    )
    pg = f"1.0 ms  execute S_1: {step}"
    my = "Execute\t" + step.replace('"', "`")
    for source, logs in (
        ("erp", [pg, pg.replace("execute ", "execute fetch from "), step]),
        ("wms", [my, "Prepare" + my[7:], step]),
    ):
        assert list(study.source_steps(source, logs)) == [
            (_sha(queryid), dict(source=source, size=521, fields=["desk_id"], group=["desk_id"], count=True))
        ]


@pytest.mark.parametrize("change", ["elapsed", "bytes", "similar_table", "count_flag"])
def test_well_formed_substitutions_cannot_change_sealed_measurements(change: str) -> None:
    from trial import transfer_score as score

    data = score.load()
    read = data[20]
    if change == "elapsed":
        read["ns"] += 1
    elif change == "bytes":
        read["stream"][1] += 1
    elif change == "similar_table":
        data[19]["tables"][0] = data[19]["tables"][0].replace("profile_521", "profile_52100")
    else:
        grouped = next(tag for tag in read["tags"] if tag["group"])
        grouped["count"] = False
    with pytest.raises(ValueError):
        score.audit(data)


def test_peak_memory_scope_sensitivity_keeps_both_interpretations_separate() -> None:
    from trial import transfer_score as score

    records = score.audit(score.load())
    assert sum(r["phase_peak"] > r["memory"] for r in records) == 318
    main = score.compare(records)
    peak = score.compare(records, all_phases=True)
    assert Counter(c["arm"] for c in peak if c["passed"]) == {"grouped": 12, "split": 6}
    assert all(c["passed"] == c["conservative"] for c in peak)
    assert {
        (c["source"], c["size"], c["shape"], c["arm"])
        for c, d in zip(peak, main, strict=True)
        if c["passed"] != d["passed"]
    } == {
        ("wms", 521, "all", "grouped"),
        ("wms", 521, "all", "split"),
        ("wms", 12011, "text", "grouped"),
        ("erp", 55003, "text", "grouped"),
    }
    assert score.qualifies(peak, "text", "grouped") and not score.qualifies(main, "text", "grouped")
    assert score.compare(records) == main
