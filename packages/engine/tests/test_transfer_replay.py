"""An audited result must reconcile every attempt and each database event."""

import json

from trial.transfer_replay import ROOT, replay


def test_reconcile():
    result = replay()
    assert result == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    assert result["controls"] == 417
    assert len(result["cases"]) == 264
    for phase in ("archived", "candidate"):
        for path in result["summary"][phase].values():
            assert sum(path["first"].values()) == 64
            assert sum(path["repeat"].values()) == 8
            assert path["unsupported"] == {"correct_gap": 16}
            assert len(path["stability"]["identical"]) + len(path["stability"]["changes"]) == 8
