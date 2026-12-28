"""Registration must fail closed even before any live target is available."""

import pytest

from trial import role_study as study


def test_study_checks_source_identity(monkeypatch):
    jobs, pins = study.locked()
    assert len(jobs) == len(pins["order"]) == 90
    monkeypatch.setattr(study, "MANIFEST", "f" * 64)
    with pytest.raises(ValueError):
        study.locked()


@pytest.mark.parametrize(
    "entries", [[None], [{}, None], [{"audit": [None]}], [{"audit": []}], [{"audit": [{}]}, False]]
)
def test_never_accept_an_untyped_observation(monkeypatch, entries):
    monkeypatch.setattr(study, "locked_inputs", lambda *_: ([], [], [], {}, {}))
    with pytest.raises(ValueError):
        study.reproduce("", "", entries, 0)
