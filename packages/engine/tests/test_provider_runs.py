"""A new provider run must leave the evidence used for the original comparison intact."""

import json
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import httpx
import pytest

from ontaix_engine.native.native_engine import NativeEngine
from tests.drafting_reference import reference_data
from tests.test_native_engine import FakeModel, FakeSource
from tests.test_nvidia_engine import _engine
from tests.test_trial_discovery import DEFECTS
from tests.test_trial_rescore import _add_context
from trial import check_drafting, common, rescore, run_discovery, run_drafting, trino_source, truth


@pytest.fixture
def local(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    doc = reference_data()
    _add_context(doc)
    doc.update(DEFECTS)
    doc["generator"]["as_of"] = "2026-10-01"
    monkeypatch.setattr(common, "RESULTS", tmp_path / "archive")
    monkeypatch.setattr(common, "REPO", tmp_path)
    monkeypatch.setattr(common, "LOGS", tmp_path)
    monkeypatch.setattr(truth, "load", lambda: doc)
    monkeypatch.delenv("T001_KEEP_LABEL", raising=False)
    return doc


def _repeat(stage: str, provider: str, monkeypatch: pytest.MonkeyPatch) -> None:
    if stage == "drafting":
        monkeypatch.setattr(sys, "argv", ["trial.run_drafting", provider])
        monkeypatch.setattr(trino_source.TrinoMetadataSource, "tables", lambda self, refs: [])

        def unavailable(client: httpx.Client, request: httpx.Request, **kwargs: Any) -> httpx.Response:
            raise httpx.ConnectError("unavailable", request=request)

        monkeypatch.setattr(httpx.Client, "send", unavailable)
        run_drafting.main()
    else:
        monkeypatch.setattr(sys, "argv", ["trial.run_discovery", provider, "--no-compile"])
        monkeypatch.setattr(common, "scope_tables", lambda source: ())
        monkeypatch.setattr(
            common,
            "native_engine",
            lambda source: NativeEngine(FakeModel([{"bindings": []}]), FakeSource([], {})),
        )
        monkeypatch.setattr(common, "nvidia_engine", _engine)
        run_discovery.main()


@pytest.mark.parametrize("stage", ["drafting", "discovery"])
@pytest.mark.parametrize("provider", ["native", "nvidia"])
def test_successive_runs_keep_the_first_and_each_repeat(
    local: dict[str, Any],
    stage: str,
    provider: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    name = f"{stage}-{provider}"
    original = common.write_result(name, {"run": name, "label": "original"})
    before = original.read_bytes()
    for _ in range(2):
        _repeat(stage, provider, monkeypatch)
        assert original.read_bytes() == before
    paths = list((common.REPO / ".engine" / "runs").glob(f"*/{name}.json"))
    assert len(paths) == 2
    output = capsys.readouterr().out
    for path in paths:
        assert str(path) in output
        payload = json.loads(path.read_text(encoding="utf-8"))
        assert payload["run"] == name and payload["truth_data_sha256"] == local["generator"]["data_sha256"]
        if stage == "drafting":
            assert payload["correct"] == 0 and len(payload["rows"]) == 15
            assert all(row["run_error"] for row in payload["rows"])
        else:
            assert payload["engine"] == payload["result"]["engine"]


def test_competing_writers_cannot_choose_the_same_file(local: dict[str, Any]) -> None:
    def write(n: int) -> Path:
        return common.write_provider_run("drafting-native", {"sequence": n})

    with ThreadPoolExecutor(max_workers=6) as pool:
        paths = list(pool.map(write, range(24)))
    assert len(set(paths)) == len(paths)
    assert common.RESULTS / "drafting-native.json" in paths
    assert [json.loads(p.read_bytes())["sequence"] for p in paths] == list(range(24))


@pytest.mark.parametrize("provider", ["native", "nvidia"])
def test_selected_repeat_and_original_control_are_checked_without_writing(
    local: dict[str, Any], provider: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for side in ("native", "nvidia"):
        _repeat("drafting", side, monkeypatch)
    _repeat("drafting", provider, monkeypatch)
    (repeat,) = (common.REPO / ".engine" / "runs").glob("*/*.json")
    original = common.RESULTS / repeat.name
    original.write_text("invalid archive", encoding="utf-8")
    capsys.readouterr()
    monkeypatch.setattr(sys, "argv", ["trial.check_drafting", f"--{provider}-report", str(repeat)])
    paths = [repeat, *common.RESULTS.glob("*.json")]
    before = [p.read_bytes() for p in paths]
    check_drafting.main()
    output = capsys.readouterr().out
    assert output.count("0/15") == 2 and output.count("(selected report)") == 1
    assert [p.read_bytes() for p in paths] == before


@pytest.mark.parametrize("corrupt", ["provider", "label", "fingerprint", "question", "missing"])
def test_invalid_repeat_stops_a_paired_check(
    local: dict[str, Any], corrupt: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for side in ("native", "nvidia"):
        _repeat("drafting", side, monkeypatch)
    payload = rescore.read_run("drafting-native", local)
    if corrupt == "provider":
        payload["engine"] = "nvidia-auto-ontology"
    elif corrupt == "label":
        payload["run"] = "drafting-native-partial"
    elif corrupt == "fingerprint":
        payload["truth_data_sha256"] = "b" * 64
    elif corrupt == "question":
        payload["rows"][0]["question"] = "different"
    chosen = common.REPO / "repeat.json"
    if corrupt != "missing":
        chosen.write_text(json.dumps(payload), encoding="utf-8")
    capsys.readouterr()
    monkeypatch.setattr(sys, "argv", ["trial.check_drafting", "--native-report", str(chosen)])
    with pytest.raises(SystemExit) as stopped:
        check_drafting.main()
    assert stopped.value.code and not capsys.readouterr().out


@pytest.mark.parametrize("existing", [False, True])
def test_interrupted_stream_does_not_publish_a_truncated_report(
    local: dict[str, Any], existing: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = common.RESULTS / "discovery-native.json"
    if existing:
        common.write_result("discovery-native", {"evidence": "earlier"})
    previous = original.read_bytes() if existing else None
    original_open = Path.open

    def interrupt(path: Path, mode: str = "r", *args: Any, **kwargs: Any) -> Any:
        stream = original_open(path, mode, *args, **kwargs)
        if "w" in mode or "x" in mode:
            write = stream.write

            def failed_write(data: str) -> int:
                write(data[:1])
                raise OSError("interrupted output")

            edit.setattr(stream, "write", failed_write)
        return stream

    with monkeypatch.context() as edit:
        edit.setattr(Path, "open", interrupt)
        with pytest.raises(OSError, match="interrupted output"):
            common.write_provider_run("discovery-native", {"evidence": "latest"})
    assert (original.read_bytes() if original.exists() else None) == previous
    assert not list((common.REPO / ".engine" / "runs").rglob("*.json"))


def test_nonfinite_records_do_not_create_a_primary_file(local: dict[str, Any]) -> None:
    with pytest.raises(ValueError):
        common.write_provider_run("drafting-native", {"measure": float("nan")})
    assert not (common.RESULTS / "drafting-native.json").exists()


@pytest.mark.parametrize("provider", ["native", "nvidia"])
def test_a_second_selection_for_the_same_provider_is_not_silently_substituted(
    local: dict[str, Any], provider: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for side in ("native", "nvidia"):
        _repeat("drafting", side, monkeypatch)
    flag = f"--{provider}-report"
    path = str(common.RESULTS / f"drafting-{provider}.json")
    capsys.readouterr()
    monkeypatch.setattr(sys, "argv", ["trial.check_drafting", flag, "missing.json", flag, path])
    with pytest.raises(SystemExit) as stopped:
        check_drafting.main()
    assert stopped.value.code and not capsys.readouterr().out


def test_an_unavailable_archive_keeps_the_complete_run_locally(
    local: dict[str, Any], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def unavailable(pending: Path, original: Path) -> None:
        raise OSError("Archive unavailable")

    monkeypatch.setattr(common, "_publish_primary", unavailable)
    path = common.write_provider_run("discovery-nvidia", {"evidence": "complete"})
    notice = capsys.readouterr().err
    assert "Primary archive unavailable" in notice and str(path) in notice
    assert not (common.RESULTS / "discovery-nvidia.json").exists()
    assert path.is_relative_to(common.REPO / ".engine" / "runs")
    assert json.loads(path.read_bytes()) == {"evidence": "complete"}


def test_unknown_primary_name_is_refused(local: dict[str, Any]) -> None:
    with pytest.raises(ValueError):
        common.write_provider_run("drafting-native-partial", {})
    assert not common.RESULTS.exists()


def test_publish_never_replaces_an_existing_primary(tmp_path: Path) -> None:
    original = tmp_path / "drafting-native.json"
    pending = tmp_path / "pending"
    original.write_text("first", encoding="utf-8")
    pending.write_text("next", encoding="utf-8")
    with pytest.raises(FileExistsError):
        common._publish_primary(pending, original)
    assert original.read_text(encoding="utf-8") == "first"
    assert pending.read_text(encoding="utf-8") == "next"


@pytest.mark.parametrize("stage", ["lookup", "publication"])
def test_warnings_as_errors_cannot_discard_a_complete_fallback(
    local: dict[str, Any], stage: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = common.RESULTS / "drafting-native.json"
    exists = Path.exists

    def inaccessible(path: Path) -> bool:
        if path == original:
            raise PermissionError("restricted archive")
        return exists(path)

    def refused(pending: Path, target: Path) -> None:
        raise PermissionError("restricted archive")

    with monkeypatch.context() as edit, warnings.catch_warnings():
        warnings.simplefilter("error")
        if stage == "lookup":
            edit.setattr(Path, "exists", inaccessible)
        else:
            edit.setattr(common, "_publish_primary", refused)
        path = common.write_provider_run("drafting-native", {"sequence": 17})
    assert path.is_relative_to(common.REPO / ".engine" / "runs")
    assert json.loads(path.read_bytes()) == {"sequence": 17} and not original.exists()
