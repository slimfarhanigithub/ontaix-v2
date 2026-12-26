"""Audit the new study without model inference, execution or historical answers."""

import json

import pytest

from trial import paired_study as study
from trial.meter_score import DISTRIBUTED, VALIDATE
from trial.portable_fixtures import DOMAINS
from trial.portable_truth import COUNTER
from trial.postgres_load import _sha, _strict


def test_registration_checks_the_manifest_and_fresh_gaps(monkeypatch, tmp_path):
    gaps = {str(d): [f"unavailable role in {d}"] for d in DOMAINS}
    (tmp_path / "gaps.json").write_text(json.dumps(gaps), encoding="utf-8")
    raw = json.dumps({"candidate": "test"})
    path = tmp_path / "inputs.json"
    path.write_text(raw, encoding="utf-8")
    monkeypatch.setattr(study, "ROOT", tmp_path)
    monkeypatch.setattr(study, "MANIFEST", _sha(raw))
    monkeypatch.setattr(study, "manifest", lambda: json.loads(raw))
    monkeypatch.setattr(study, "registered", lambda: ([], {"order": []}))
    monkeypatch.setattr(study, "targets", lambda: ({"main": 1}, {"extra": 2}))
    monkeypatch.setattr(study, "confirmed", lambda *_: None)
    monkeypatch.setattr(study.score, "locked", lambda *_: [])
    assert study.locked_inputs("", "") == ([], [], gaps, {"main": 1}, {"extra": 2})
    path.write_text(raw + " ", encoding="utf-8")
    with pytest.raises(ValueError):
        study.locked()
    path.write_text(raw, encoding="utf-8")
    monkeypatch.setattr(study, "manifest", lambda: {})
    with pytest.raises(ValueError):
        study.locked()


@pytest.mark.parametrize("entries", [[None], [{"audit": []}], [{"audit": [None]}], [{"audit": [{}]}, False]])
def test_never_accept_untyped_observations(monkeypatch, entries):
    monkeypatch.setattr(study, "locked_inputs", lambda *_: ([], [], {}, {}, {}))
    with pytest.raises(ValueError):
        study.reproduce("", "", entries, 0)


def test_one_witness_per_original_admission_and_none_for_missing_facts(monkeypatch):
    visits = []
    monkeypatch.setattr(study, "confirmed", lambda *_: None)
    sql = "SELECT COUNT(*) FROM memory.ops.portable_51_dye_treatments"
    base = dict(domain=51, index=2, repeat=False, kind="sql", arm="langchain", sql=sql)
    rows = [base, dict(base, repeat=True), dict(base, index=4), dict(base, kind="blocked", sql=None)]
    extra = {(d, i, COUNTER): (7, 7) for d in DOMAINS for i in range(4)}

    def observe(domain, seed, statement):
        visits.append((domain, seed, statement))
        return [[5]], 1, None

    for bad in ((7, 8), (0, 0), (False, False)):
        with pytest.raises(ValueError):
            study.additional([], rows, extra | {(53, 3, COUNTER): bad}, observe)
    cells = study.additional([], rows, extra, observe)
    assert visits == [(51, COUNTER, sql)]
    assert len(cells) == 1 and cells[0]["position"] == 0
    assert cells[0]["status"] == "wrong_number" and cells[0]["observed"] == 5


def _event(identifier, statement, catalogs=()):
    return dict(
        id=_sha(str(identifier)),
        sql=_sha(statement),
        user="native",
        inputs=list(catalogs),
        client="t001-native",
        group=["trial"],
        state="FINISHED",
        error=None,
        ns=1,
        decimal=None,
    )


@pytest.mark.parametrize("seed", [0, COUNTER])
def test_both_audit_paths_bind_the_new_population_and_require_complete_plans(monkeypatch, seed):
    sample = ([(51, seed)],)
    parts = [("setup", ""), ("inspect", ""), ("view", "")]
    visits = []

    def fixture(domain, number):
        visits.append((domain, number))
        return sample, [parts]

    monkeypatch.setattr(study, "population", fixture)
    audit = []
    for i, (statement, _) in enumerate(parts):
        for prefix in (VALIDATE, DISTRIBUTED):
            audit.append(_event(len(audit), prefix + statement))
        audit.append(_event(len(audit), statement, ("memory",) if i == 1 else ()))
    setup = dict(domain=51, seed=seed, source=_sha(_strict(sample)), audit=audit)
    sql = "SELECT COUNT(*) FROM memory.ops.portable_51_dye_treatments"
    plans = [_event(10, VALIDATE + sql), _event(11, DISTRIBUTED + sql)]
    read: dict = dict(domain=51, seed=seed, rows=[[7]], audit=[*plans, _event(12, sql, ("memory",))])
    replay = study._Replay([setup, read], set(), counter=seed == COUNTER)
    assert replay.execute(51, seed, sql) == ([[7]], 3, None)
    assert replay.finish(1) == dict(actual_reads=1, events=12, populations=1)
    assert visits == [(51, seed)]
    for invalid in (
        [dict(setup, source=_sha("other data")), read],
        [dict(setup, seed=float(seed)), read],
        [setup, dict(read, audit=plans)],
        [setup, dict(read, audit=[*plans[1:], read["audit"][-1]])],
        [setup, dict(read, audit=[plans[0], plans[0], read["audit"][-1]])],
        [setup, dict(read, seed=not seed)],
        [setup, read, read],
    ):
        with pytest.raises(ValueError):
            replay = study._Replay(invalid, set(), counter=seed == COUNTER)
            replay.execute(51, seed, sql)
            replay.finish(1)
    with pytest.raises(ValueError):
        study._Replay([setup, read], {_sha("12")}, counter=seed == COUNTER).execute(51, seed, sql)
