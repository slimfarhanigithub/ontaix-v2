"""Check the transfer audit against the archive and independently count each cell."""

import json
from collections import Counter

from trial.integer_requests import ARMS
from trial.integer_transfer import COMMON, WIDE, attempts
from trial.integer_transfer_replay import ROOT, replay


def test_reproduce_all_numerical_opportunities_without_omitting_vetoes():
    report = replay()
    assert report == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    observed = report["cases"]
    assert sum(map(len, observed.values())) == 2310
    assert (
        sum(r["read_ms"] is not None for rows in observed.values() for r in rows)
        == report["read_ms"]["count"]
    )
    for phase in ("archived", "candidate"):
        for arm in ARMS:
            summary = report["comparison"]["full"][phase][arm]
            assert Counter(summary["gaps"].values()) == {"correct_gap": 6}
            for section, repeat in (("first", False), ("repeats", True)):
                data = summary[section]
                jobs = [a for a in attempts() if a.arm == arm and a.repeat == repeat and a.position < 9]
                assert len(data["attempts"]) == len(jobs) == (3 if repeat else 27)
                cells = []
                for a in jobs:
                    seeds = COMMON + WIDE if a.domain == 40 else COMMON
                    status = data["attempts"][a.key[:5]]
                    if a.proposed is None:
                        assert a.status == status == "blocked"
                        cells.extend([status] * len(seeds))
                        continue
                    key = a.key + (
                        "-candidate" if phase == "candidate" and a.proposed != a.revised else "-archived"
                    )
                    rows = observed[key]
                    assert tuple(r["seed"] for r in rows) == seeds
                    assert (status == "correct") == all(r["verdict"] == "correct" for r in rows)
                    cells.extend(r["verdict"] for r in rows)
                assert Counter(cells) == data["cells"]
                assert sum(data["cells"].values()) == (71 if repeat else 639)
                common = report["comparison"]["common"][phase][arm][section]
                assert sum(common["cells"].values()) == len(jobs) * 19
