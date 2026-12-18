"""Fixtures of trial T-002.

The stack must run: the reference data loaded (`refdata-load`) and the Trino of the profile trial-t002.
The measures of the whole run are written to results/measures.json at the end of the session. Tests that
read TPC-H are marked `tpch` and are skipped in hosted CI (environment variable CI set): TPC-H is only
generated and measured on machines the team controls.
"""

from __future__ import annotations

import os

import pytest

from trial import contracts_files, measures, sources, trino_client

RECORDER = measures.Recorder()


def pytest_collection_modifyitems(config, items):
    if os.environ.get("CI"):
        skip = pytest.mark.skip(reason="TPC-H is never generated or measured in hosted CI")
        for item in items:
            if "tpch" in item.keywords:
                item.add_marker(skip)


@pytest.fixture(scope="session")
def trino_version() -> str:
    try:
        run = trino_client.run("SELECT node_version FROM system.runtime.nodes")
    except Exception as exc:  # Trino is not running
        pytest.fail(f"the Trino of the profile trial-t002 is not reachable: {type(exc).__name__}")
    return run.rows[0][0]


@pytest.fixture(scope="session")
def stack(trino_version):
    contracts_files.declare()
    return trino_version


@pytest.fixture(scope="session")
def recorder(stack):
    """Collects the measures; the reference data must not be reloaded while the trial runs.

    The engines are shared with other work on the same machine: a reload in the middle of a run would
    mix two loads in one set of measures, so the load markers are read at the start and at the end.
    """
    before = sources.load_markers()
    yield RECORDER
    after = sources.load_markers()
    path = RECORDER.write(
        trino_version=stack, extra={"reference_data_at_start": before, "reference_data_at_end": after}
    )
    print(f"\nT-002 measures written to {path}")
    assert before == after, "the reference data was reloaded during the run: its measures are not valid"
