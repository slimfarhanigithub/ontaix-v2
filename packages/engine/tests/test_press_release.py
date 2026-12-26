"""Only released bindings may make a print-job question answerable."""

import pytest
import sqlglot
from sqlglot import exp

from trial import press_holdout as fixture
from trial import press_release as study


def test_the_genuine_identifier_is_separate_from_the_docket_and_verified_flags() -> None:
    base, bound, account = study.catalogs()
    assert [len(r.properties) for r in (base, bound, account)] == [8, 14, 15]
    assert account.properties[:-1] == bound.properties
    assert bound.properties[:8] == base.properties
    for cat in (base, bound, account):
        assert study.allowed("SELECT COUNT(*) FROM memory.ops.print_jobs WHERE docket='K17'", cat)
        assert not study.allowed("SELECT COUNT(*) FROM memory.ops.other", cat)
        assert not study.allowed("SELECT COUNT(*) FROM print_jobs", cat)
        assert not study.allowed("SELECT COUNT(*) FROM memory.ops.print_jobs WHERE other='K17'", cat)
        assert study.allowed("SELECT COUNT(*) FROM memory.ops.print_jobs WHERE account_code='K17'", cat) == (
            cat is account
        )
        for flag in bound.properties[8:]:
            assert flag.description
            sql = f"SELECT COUNT_IF(j.{flag.column}) FROM memory.ops.print_jobs j"
            assert study.allowed(sql, cat) == (cat is not base)


@pytest.mark.parametrize("seed", fixture.SEEDS + fixture.BOUNDARY_SEEDS)
def test_all_literals_are_typed_and_the_same_codes_have_different_memberships(seed: int) -> None:
    jobs = fixture.rows(seed)
    view = sqlglot.parse_one(study.view_body(seed), read="trino")
    assert isinstance(view, exp.Select) and not list(view.find_all(exp.Table))
    (values,) = view.find_all(exp.Values)
    assert len(values.expressions) == len(jobs)
    for code in ("K17", "B26"):
        docket = {j[0] for j in jobs if j[6] == code}
        account = {j[0] for j in jobs if j[8] == code}
        assert docket - account and account - docket
    outputs = [(*job[:8], *study.facts(job), job[8]) for job in jobs]
    study.verify(seed, outputs)
    for i in range(8, 15):
        bad = list(outputs[0])
        value = bad[i]
        if i < 14:
            assert type(value) is bool
            bad[i] = int(value)
        else:
            bad[i] = None
        with pytest.raises(ValueError):
            study.verify(seed, [tuple(bad), *outputs[1:]])
    with pytest.raises(ValueError):
        study.verify(seed, outputs[1:])
    for job in jobs:
        _, _, _, due, finish, state, docket_value, _, _ = job
        eligible, timely, open_job, scheduled, absent, unusable = study.facts(job)
        assert eligible == (state == "C" and due is not None and finish is not None)
        assert timely == (eligible and due is not None and finish is not None and finish <= due)
        assert open_job == (state in ("C", "P"))
        assert scheduled == (open_job and due is not None)
        assert absent == (docket_value is None)
        assert unusable == (docket_value is None or docket_value.strip(" -") == "")


def test_account_queries_are_answerable_only_on_the_identity_release() -> None:
    for label in ("native", "llamaindex", "langchain"):
        expected = {**fixture.GAPS, **{f"I{i:02}": "account" for i in range(1, 5)}}
        for index, suffix in enumerate(("", "_bound", "_account")):
            arm = label + suffix
            assert study.release_index(arm) == index
            assert study.gaps(arm) == (expected if index < 2 else fixture.GAPS)
        with pytest.raises(ValueError):
            study.gaps(label + "_unknown")


def test_only_registered_populations_can_be_rendered() -> None:
    with pytest.raises(ValueError):
        study.view_body(42)
