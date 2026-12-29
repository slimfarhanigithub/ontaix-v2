"""Retention and authorization invariants for the four-domain sum audit."""

import re
from collections import Counter

from trial import wide_transfer_study as study
from trial.holdout_policy import screen
from trial.transfer_study import attempts as archived


def test_reconcile_every_original_decision_and_scoped_plan():
    old = archived()
    latest = study.attempts()
    assert len(latest) == len(old) == 264
    assert Counter(a.status for a in latest) == {
        "sql": 137,
        "blocked": 78,
        "false_refusal": 1,
        "correct_gap": 48,
    }
    assert [len(study.plans(d)) for d in study.DOMAINS] == [52, 34, 28, 30]
    assert len(study.runs()) == 144
    changed = Counter()
    for a, b in zip(old, latest, strict=True):
        assert a.key == b.key and a.status == b.status
        assert bool(a.proposed) == bool(b.proposed) == bool(b.revised)
        if b.proposed and b.revised:
            assert screen(b.proposed, b.domain) is screen(b.revised, b.domain) is None
            if b.proposed != b.revised:
                changed[b.key[:5]] += 1
                assert "DECIMAL(38,0)" in b.revised
    assert changed == {"34-00": 2, "34-11": 2, "35-17": 1, "36-00": 1, "37-08": 1}


def test_full_reference_population_and_no_reused_input_tables():
    data = list(study.populations())
    assert len(data) == 108
    tables = set()
    for d, s, f in data:
        assert sum(type(n) is int for n in study.targets(d, s)) == 16
        _, commands = f(d, s)
        for group in commands:
            for _, prefix in group:
                if prefix.startswith("CREATE TABLE "):
                    assert prefix not in tables
                    tables.add(prefix)
    assert len(tables) >= 162
    assert re.fullmatch(r"[a-f0-9]{64}", study.fingerprint())
