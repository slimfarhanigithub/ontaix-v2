"""Audit the entire previous scripted corpus and require identical integer-bank decisions."""

import json
from collections import Counter
from unittest.mock import patch

from trial import candidate_preflight as scenarios
from trial.postgres_load import _check
from trial.wide_rank_preflight import PREVIOUS
from trial.wide_rank_preflight import preflight as baseline


def preflight():
    original = scenarios.assess
    checked = Counter()

    def compare(job, payload, peer, **kwargs):
        prior = original(job, payload, peer, **kwargs)
        if kwargs.get("wide_ranks"):
            current = original(job, payload, peer, **kwargs, derived=True)
            _check(current == prior)
            checked[job["arm"]] += 1
        return prior

    with patch.object(scenarios, "assess", compare):
        previous = baseline()
    _check(
        previous
        == json.loads((PREVIOUS.parent / "wide-rankings" / "preflight.json").read_text(encoding="utf-8"))
    )
    _check(dict(checked) == previous["checked"])
    return dict(checked=checked, trace=previous["trace"])


if __name__ == "__main__":
    print(json.dumps(preflight(), sort_keys=True))
