"""The delegated choice is native. Other providers require an explicit trial call."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import cast

import pytest

from ontaix_engine import create_engine
from ontaix_engine.engine import Engine
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.models.snapshot import EngineSnapshot
from ontaix_engine.native.chat_model import ChatModelError
from ontaix_engine.native.native_engine import NativeEngine
from tests.test_native_engine import GOOD_SQL, FakeModel, FakeSource
from tests.test_validation import CATALOG
from trial import common
from trial.trino_source import TrinoMetadataSource


def test_product_factory_needs_no_vendor_service_or_trial_modules() -> None:
    code = """import sys
from ontaix_engine import create_engine
assert not any(k.startswith(('ontaix_engine.nvidia','trial.')) for k in sys.modules)
"""
    subprocess.run([sys.executable, "-B", "-c", code], check=True, cwd=Path(__file__).parents[1])


def test_factory_binds_only_the_injected_source_and_stateless_snapshot() -> None:
    model = FakeModel([{"answerable": True, "sql": GOOD_SQL, "missing": [], "confidence": 0.95}])
    source = FakeSource([], {})
    engine = create_engine(model, source)
    assert isinstance(engine, Engine) and isinstance(engine, NativeEngine)
    assert engine.name == "native"
    other = create_engine(FakeModel([]), FakeSource([], {}))
    assert other is not engine
    draft = engine.draft_query("Which deliveries were late?", CATALOG)
    assert isinstance(draft, DraftedQuery) and draft.executed_by_engine is False
    assert source.planned == [draft.sql]
    snapshot = engine.snapshot()
    assert snapshot.engine == "native" and snapshot.content == ""
    other.restore(snapshot)
    with pytest.raises(ValueError):
        other.restore(EngineSnapshot.of("nvidia-auto-ontology", snapshot.format, ""))


def test_a_failed_model_does_not_trigger_a_vendor_fallback_or_a_false_refusal() -> None:
    class Broken(FakeModel):
        def complete_json(self, system: str, user: str) -> dict:
            raise ChatModelError("unavailable")

    src = FakeSource([], {})
    result = create_engine(Broken([]), src).draft_query("What is the total?", CATALOG)
    assert isinstance(result, DraftRefused) and result.failed and not result.missing
    assert not src.planned


def test_the_frozen_trial_still_has_both_explicit_routes() -> None:
    assert common.native_engine(TrinoMetadataSource()).name == "native"
    assert common.nvidia_engine().name == "nvidia-auto-ontology"


@pytest.mark.parametrize("attempts", [True, False, 0, -1, 5, 9, 2.0, "2", None])
def test_invalid_attempt_limits_cannot_start_a_model_run(attempts: object) -> None:
    for build in (create_engine, NativeEngine):
        model = FakeModel([])
        source = FakeSource([], {})
        with pytest.raises(ValueError, match="at most three corrections"):
            build(model, source, max_attempts=cast(int, attempts))
        assert not model.prompts and not source.planned


@pytest.mark.parametrize("attempts", [1, 2, 3, 4])
def test_one_initial_draft_and_no_more_than_three_corrections(attempts: int) -> None:
    wrong = {"answerable": True, "sql": "SELECT COUNT(*) FROM unapproved", "missing": []}
    for build in (create_engine, NativeEngine):
        model = FakeModel([wrong] * attempts)
        source = FakeSource([], {})
        result = build(model, source, max_attempts=attempts).draft_query("How many?", CATALOG)
        assert isinstance(result, DraftRefused) and result.failed and not result.missing
        assert result.attempts == len(model.prompts) == attempts and not source.planned
        unit = "attempt" if attempts == 1 else "attempts"
        assert result.reason == f"no valid query after {attempts} {unit}"


def test_planning_rejections_consume_the_same_budget_as_release_rejections() -> None:
    wrong = {"answerable": True, "sql": "SELECT COUNT(*) FROM unapproved", "missing": []}
    valid = {"answerable": True, "sql": GOOD_SQL, "missing": []}
    for build in (create_engine, NativeEngine):
        for default in (True, False):
            model = FakeModel([wrong, valid, valid, valid])
            source = FakeSource([], {})
            source.plan_errors = ["invalid", "invalid", None]
            engine = build(model, source) if default else build(model, source, max_attempts=4)
            result = engine.draft_query("How many deliveries were late?", CATALOG)
            if default:
                assert isinstance(result, DraftRefused) and result.failed
                assert result.attempts == len(model.prompts) == 3
            else:
                assert isinstance(result, DraftedQuery) and not result.executed_by_engine
                assert result.attempts == len(model.prompts) == 4
            assert source.planned == [GOOD_SQL] * (result.attempts - 1)
