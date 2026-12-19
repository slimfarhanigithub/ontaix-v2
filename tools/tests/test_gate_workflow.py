"""The gate needs the evidence of every wave it closes, including the W0 reference data."""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
GATE = (ROOT / ".github/workflows/gate.yml").read_text(encoding="utf-8")


def _job(name: str) -> str:
    body = GATE.split(f"\n  {name}:\n", 1)[1]
    return re.split(r"^  [\w-]+:", body, maxsplit=1, flags=re.MULTILINE)[0]


# proves: US-147/C2 [part]
@pytest.mark.parametrize("name", ["reference-data", "reference-data-stack"])
def test_reference_evidence_reaches_the_trace_and_verdict_of_every_wave(
    name: str,
) -> None:
    producer = _job(name)
    assert not re.search(r"^    if:", producer, re.MULTILINE)
    assert "inputs.wave" not in producer
    assert f'--junitxml="$GITHUB_WORKSPACE/junit/{name}.xml"' in producer
    assert f"name: junit-gate-{name}\n" in producer
    for consumer in ("trace", "verdict"):
        job = _job(consumer)
        needs = re.search(r"^    needs: \[([^]]+)\]", job, re.MULTILINE)
        assert needs and name in needs.group(1).split(", ")
        assert "\n    if: ${{ !cancelled() }}\n" in job
    variable = "REFDATA_STACK" if name.endswith("-stack") else "REFDATA"
    assert f"{variable}: ${{{{ needs.{name}.result }}}}" in _job("verdict")


def test_hosted_reference_jobs_exclude_tpch() -> None:
    stack = _job("reference-data-stack")
    assert 'run: uv run --frozen pytest -m "not stack and not tpch"' in _job(
        "reference-data"
    )
    assert 'run: uv run --frozen pytest -m "stack and not tpch"' in stack
    assert "for source in erp fin wms; do" in stack
    assert re.findall(r"--source (\S+)", stack) == ['"$source"']
    assert "WITH_TPCH" not in GATE


# proves: US-147/C2 [part]
@pytest.mark.parametrize(
    ("data", "stack"),
    [
        ("success", "success"),
        ("skipped", "success"),
        ("failure", "success"),
        ("success", "skipped"),
        ("success", "failure"),
    ],
)
def test_verdict_requires_both_reference_jobs_to_succeed(data: str, stack: str) -> None:
    # Run the actual job checks between the main-branch lookup and the summary, offline.
    verdict = _job("verdict")
    checks = verdict.split("\n          esac\n", 1)[1].split("\n          {", 1)[0]
    script = f"""
        TRACE=success UPGRADE=success NIGHTLY=success SUITES=success MISSING='' FAILED=''
        REFDATA=$1 REFDATA_STACK=$2
        for WAVE in W{{0..8}}; do
            problems=''
            {checks}
            printf '%s:%s\\n' "$WAVE" "$problems"
        done
    """
    bash = "bash"
    if sys.platform == "win32":
        # Use the shell that ships with Git for Windows, independent of WSL.
        git = shutil.which("git")
        assert git
        bash = str(Path(git).parents[1] / "bin/bash.exe")
    run = subprocess.run(
        [bash, "-euc", script, "verdict", data, stack],
        capture_output=True,
        text=True,
        check=True,
    )
    lines = run.stdout.splitlines()
    assert len(lines) == 9
    for n, line in enumerate(lines):
        wave, problems = line.split(":", 1)
        assert wave == f"W{n}"
        if data == stack == "success":
            assert not problems
        else:
            assert (data if data != "success" else stack) in problems
    assert 'if [ -n "$problems" ]; then' in verdict and "exit 1" in verdict


def test_gate_requires_a_complete_download_and_still_reports_gaps_on_failure() -> None:
    trace = _job("trace")
    download, report = trace.split("      - name: trace --gate\n")
    assert "actions/download-artifact@" in download and "pattern: junit-*" in download
    assert "continue-on-error" not in trace
    step = report.split("      - name:", 1)[0]
    assert "if: ${{ !cancelled() }}" in step
    assert (
        'tools/trace.py --gate "$WAVE" --results junit --require-gate-artifacts' in step
    )
    assert 'exit "$code"' in step
