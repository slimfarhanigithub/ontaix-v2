"""Verify the label controls without invoking the new label checker."""

import sqlite3
from contextlib import closing

import pytest

from trial import integer_requests
from trial.integer_policy import screen
from trial.label_controls import cases
from trial.rank_study import BANKS, populations
from trial.shape_policy import screen as structural_screen


def test_query_templates_are_unique_and_exercise_both_legacy_errors():
    names = set()
    statements = set()
    for d in integer_requests.DOMAINS:
        rows, _ = BANKS["integer"][0](d, 4)
        paths = set()
        for case in cases(d, rows):
            assert case.name not in names and case.sql not in statements
            names.add(case.name)
            statements.add(case.sql)
            assert structural_screen(case.sql, d, requests=integer_requests) is None, case.name
            result = screen(case.sql, d)
            assert result in (None, "closed_value"), case.name
            paths.add((case.expected is not None, result))
        assert paths == {(ok, reason) for ok in (True, False) for reason in (None, "closed_value")}


def test_stable_controls_and_independent_counts_across_every_population():
    templates = {}
    positives = set()
    accepted = set()
    for bank, fixture, d, seed in populations():
        rows, _ = fixture(d, seed)
        plans = list(cases(d, rows))
        signature = [(case.name, case.sql, case.expected is not None) for case in plans]
        assert signature == templates.setdefault(d, signature)
        release = integer_requests.spec(d)
        tables = [(release["table"], release["columns"])]
        if d in integer_requests.PAIRED:
            tables.insert(0, (release["parent_table"], release["parent_fields"]))
        with closing(sqlite3.connect(":memory:")) as db:
            for (name, columns), records in zip(tables, rows, strict=True):
                db.execute(f"CREATE TABLE {name} ({','.join(columns)})")
                params = ",".join("?" for _ in columns)
                db.executemany(f"INSERT INTO {name} VALUES ({params})", records)
            db.execute("PRAGMA query_only=ON")
            for case in plans:
                if case.expected is None:
                    continue
                assert type(case.expected) is int
                accepted.add(case.name)
                if case.expected:
                    positives.add(case.name)
                result = db.execute(case.sql.replace("memory.ops.", "")).fetchall()
                assert result == [(case.expected,)], (bank, d, seed, case.name)
    assert positives == accepted


@pytest.mark.parametrize(("domain", "data"), [(37, ([],)), (39, ([],)), (38, ([], [])), (40, ())])
def test_reject_unsupported_domain_or_row_shape(domain, data):
    with pytest.raises(ValueError):
        list(cases(domain, data))
