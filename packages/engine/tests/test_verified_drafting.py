"""Keep the evaluated prompt and the release boundary together."""

import hashlib

import pytest

from ontaix_engine import create_engine
from ontaix_engine.models.catalog import CatalogTable
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native import prompts
from tests.test_native_engine import FakeModel, FakeSource
from trial import paired_benchmark as trial
from trial.evidence_json import read_object


class WithoutSamples(FakeSource):
    def draft_profile(self, table: CatalogTable) -> None:
        return None


def test_replay_exact_drafting_instructions_without_changing_the_answerability_task() -> None:
    assert hashlib.sha256(prompts.CHECK_ANSWERABLE.encode()).hexdigest().startswith("df8b31279ac6a6eb")
    assert hashlib.sha256(prompts.DRAFT_QUERY.encode()).hexdigest().startswith("df7d096ab26b536e")


@pytest.mark.parametrize(
    ("split", "key"),
    [
        ("development", "A02"),
        ("development", "A12"),
        ("development", "A14"),
        ("validation", "A09"),
        ("confirmation", "A03"),
        ("confirmation", "A11"),
        ("library", "A03"),
        ("library", "A09"),
        ("library", "R01"),
        ("library", "R02"),
    ],
)
def test_replay_real_drafts_and_refusals(split: str, key: str) -> None:
    fixture, _, name = trial.SETS[split]
    release = trial.catalog(name)
    source = WithoutSamples(list(release.tables), {})
    row = next(r for r in _follow_up()["final"][split] if r["id"] == key)
    data = {"answerable": "sql" in row, "sql": row.get("sql"), "missing": row.get("gap", [])}
    model = FakeModel([data])
    outcome = create_engine(model, source, max_attempts=1).draft_query(fixture.QUESTIONS[key], release)
    assert model.systems == [prompts.DRAFT_QUERY]
    assert "explicit user literals" in model.systems[0]
    assert "missing or ambiguous" in model.systems[0]
    assert "Leave like-typed keys unchanged" in model.systems[0]
    assert "per entity" in model.systems[0]
    if key in fixture.GAPS:
        assert isinstance(outcome, DraftRefused) and not outcome.failed
        assert list(outcome.missing) == row["gap"] and not source.planned
    else:
        assert isinstance(outcome, DraftedQuery) and not outcome.executed_by_engine
        assert source.planned == [row["sql"]] and row["verdict"] == "correct"


@pytest.mark.parametrize(
    ("split", "arm", "key"),
    [
        ("validation", "llamaindex", "A13"),
        ("validation", "langchain", "A14"),
        ("confirmation", "langchain", "A12"),
        ("library", "langchain", "A17"),
    ],
)
def test_scoped_queries_still_require_approved_comparisons(split: str, arm: str, key: str) -> None:
    release = trial.catalog(trial.SETS[split][2])
    source = WithoutSamples(list(release.tables), {})
    row = next(r for r in trial.load()[split] if r["arm"] == arm and r["id"] == key)
    model = FakeModel([{"answerable": True, "sql": row["sql"], "missing": []}])
    result = create_engine(model, source, max_attempts=1).draft_query("Draft this query", release)
    assert isinstance(result, DraftRefused) and result.failed and not source.planned


def _follow_up() -> dict:
    raw = (trial.ROOT / "follow-up.json").read_text(encoding="utf-8")
    assert (
        hashlib.sha256(raw.encode()).hexdigest()
        == "389b9fffc2e090c7c8f96e080226cba71e0e96f714556353fb3fec4c56ddd1af"
    )
    archived = read_object("follow-up", raw)
    assert archived["prompt"] == prompts.DRAFT_QUERY
    return archived


@pytest.mark.parametrize(("arm", "successes"), [("guarded", 66), ("final", 67), ("default", 69)])
def test_additional_passes_are_separate_from_the_blind_comparison(arm: str, successes: int) -> None:
    runs = _follow_up()[arm]
    assert set(runs) == {"development", "validation", "confirmation", "library"}
    exact = 0
    for split, records in runs.items():
        fixture, seeds, domain = trial.SETS[split]
        assert len(records) == len(fixture.QUESTIONS)
        assert {row["id"] for row in records} == set(fixture.QUESTIONS)
        release = trial.catalog(domain)
        targets = [fixture.expected(seed) for seed in seeds]
        for recorded in records:
            row = dict(recorded)
            key = row["id"]
            assert row["arm"] == arm
            if arm == "default":
                requests = row.pop("requests")
                assert 1 <= len(requests) <= 3
                for field in ("input", "output", "cached", "ms"):
                    assert row[field] == sum(v[field] for v in requests)
                assert all(v["status"] == 200 and v["model"] == trial.MODEL for v in requests)
            if row["verdict"] == "execution_rejected":
                assert arm == "guarded" and (split, key) in {("validation", "A14"), ("confirmation", "A13")}
                assert row["execution_error"] == "NOT_SUPPORTED" and row["answers"] == []
                continue
            gap = fixture.GAPS.get(key)
            wanted = [] if gap else [gold[key] for gold in targets]
            assert trial._verdict(row, release, gap, wanted) == row["verdict"]
            if gap:
                assert "gap" in row
            else:
                exact += int(row["verdict"] == "correct")
    assert exact == successes


@pytest.mark.parametrize(("split", "key"), [("validation", "A14"), ("confirmation", "A13")])
def test_two_actual_unsupported_shapes_and_the_successful_replacements(split: str, key: str) -> None:
    from tests.test_distributed_plan import PLAN, Probe

    driver = pytest.importorskip("trino.exceptions")
    data = _follow_up()
    bad = next(r for r in data["guarded"][split] if r["id"] == key)
    fixed = next(r for r in data["final"][split] if r["id"] == key)
    assert bad["verdict"] == "execution_rejected" and fixed["verdict"] == "correct"
    diagnostic = driver.TrinoUserError(
        {
            "errorType": "USER_ERROR",
            "errorName": "NOT_SUPPORTED",
            "message": "line 1:110: Given correlated subquery is not supported",
        }
    )
    denied = Probe(diagnostic)
    assert denied.plan(bad["sql"]) is not None
    assert len(denied.calls) == 2
    valid = Probe([(PLAN,)])
    assert valid.plan(fixed["sql"]) is None
    assert len(valid.calls) == 2
