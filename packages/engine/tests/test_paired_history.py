"""Original questions and rewrites stay development data across all five systems."""

import pytest

from trial import role_inputs
from trial.paired_history import history
from trial.portable_requests import schedule


def test_new_comparison_rejects_case_and_space_variants_from_every_previous_bank():
    known = history()
    prior, _ = role_inputs.registered()
    bank = [{k: j[k] for k in ("domain", "index", "question")} for j in prior[:75:5]]
    assert len(bank) == 15 and all(j["question"] in known for j in bank)
    with pytest.raises(ValueError):
        schedule([dict(j, question="  ".join(j["question"].upper().split())) for j in bank], known)
    sample = dict(bank[0], question=" ".join(bank[0]["question"].lower().split()))
    with pytest.raises(ValueError):
        schedule([sample, *bank[1:]], {bank[0]["question"]})
