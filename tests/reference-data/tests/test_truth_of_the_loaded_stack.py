"""US-140, issue #191: a consumer reads the truth file of the data the stack holds, and a truth file of
other data is refused.

Trial T-001 compared the loaded wms with a truth file it had generated from an older checkout of the
generator (R07 70,473 against 70,414 loaded). Nothing told it that its truth file belonged to other
data. The loader now keeps the truth file of what it loaded, and `verify` refuses any other.
"""

from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

from refdata import stack

pytestmark = pytest.mark.stack

HERE = Path(__file__).resolve().parents[1]


def test_us140_the_stack_serves_the_truth_file_of_its_loaded_data(truth, loaded):
    served = stack.stored_truth()
    assert served["generator"]["data_sha256"] == truth["generator"]["data_sha256"]
    assert served == truth


def test_us140_a_truth_file_of_the_loaded_data_is_accepted(truth, loaded):
    stack.verify(truth)


def test_us140_a_truth_file_of_other_data_is_refused(truth, loaded):
    other = copy.deepcopy(truth)
    other["generator"]["data_sha256"] = "28ed66a7b75e02bb6917ae3279ea86d4974cd1a93c5491289c6656ee215eff48"
    with pytest.raises(stack.TruthMismatch) as refused:
        stack.verify(other)
    message = str(refused.value)
    assert "28ed66a7b75e" in message and truth["generator"]["data_sha256"][:12] in message


def test_us140_the_command_line_writes_the_served_truth_and_refuses_another(truth, loaded, tmp_path):
    target = tmp_path / "truth.json"
    run = subprocess.run(
        [sys.executable, "-m", "refdata.cli", "truth", "--to", str(target)], cwd=HERE, capture_output=True, text=True
    )
    assert run.returncode == 0, run.stderr
    assert json.loads(target.read_text("utf-8")) == truth

    stale = tmp_path / "stale.json"
    other = copy.deepcopy(truth)
    other["generator"]["data_sha256"] = "0" * 64
    stale.write_text(json.dumps(other), "utf-8")
    run = subprocess.run(
        [sys.executable, "-m", "refdata.cli", "verify", "--truth", str(stale)], cwd=HERE, capture_output=True, text=True
    )
    assert run.returncode != 0
    assert "does not belong to the data loaded" in run.stderr
