"""Protocol regressions use invented envelopes and familiar wording only."""

import pytest

from trial import grounded_five as peers
from trial import pipeline_five as run
from trial import stage_path
from trial.frame_cardinality import widened
from trial.framework_compare import payload
from trial.portable_fixtures import binding
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact

BEFORE = (
    "For fabric batches that logged at least 2 Tinted treatments, "
    "sum the dye cost across all their treatments."
)
MISSING = "How many managers signed work orders?"


def _job(question=BEFORE, d=51):
    return dict(domain=d, question=question, arm="native", skip=None, index=0, repeat=False)


def _parsed(job, message, metadata=None) -> dict:
    raw = compact(message)
    reply = payload(raw)
    if metadata is not None:
        reply["usage"] = metadata
    row = dict(
        job=_sha(compact(job)),
        request=_sha(compact(run.native(job))),
        text_sha=_sha(raw),
        arm="native",
        domain=job["domain"],
    )
    run._parse(job, row, reply, None)
    run.confirmed(row, job)
    return row


def _choice(job):
    choices = run.native(job)["response_schema"]["oneOf"]
    ids = next(x["properties"]["choice"]["enum"] for x in choices if "choice" in x["properties"])
    (ident,) = ids
    return dict(choice=ident)


def test_native_sees_question_and_release_only():
    job = _job()
    locked = run.native(job)
    assert locked == peers._locked(stage_path.request(BEFORE, binding(51)))
    assert BEFORE in locked["messages"][-1]["content"]
    assert len(compact(locked).encode()) <= 8500
    assert locked == run.native(dict(job, index=3, id="different", repeat=True, answer=77))
    with pytest.raises(ValueError):
        run.native(dict(job, arm="langchain"))
    with pytest.raises(ValueError):
        run.native(dict(job, skip="unsupported"))


@pytest.mark.parametrize(
    ("question", "route"),
    [
        (BEFORE, "compose"),
        (
            "For fabric batches whose Tinted treatments cost more than 5000 cents in total, "
            "how many treatments were Rinsed?",
            "stage",
        ),
    ],
)
def test_audit_recompiles_the_bound_plan_and_rejects_all_substitutions(question, route):
    job = _job(question)
    row = _parsed(job, _choice(job))
    assert row["mode"] == route
    assert row["kind"] == "sql" and row["sql"] == widened(row["typed"], binding(51))
    assert row["attempted"] and row["selected"] == _choice(job)
    wrong = dict(choice="0" * 16)
    for change in (
        dict(roles={"new": True}),
        dict(report="wrong"),
        dict(mode="wrong"),
        dict(typed=dict(row["typed"], result=["sum", "v0"])),
        dict(sql=row["sql"] + " ", draft_sha=_sha(row["sql"] + " ")),
        dict(rewritten=True),
        dict(selected=wrong, selection_sha=_sha(compact(wrong))),
        dict(selection_sha="0" * 64),
        dict(selection="rows"),
        dict(job="1" * 64),
        dict(request="2" * 64),
        dict(text_sha="0" * 64),
        dict(draft_sha="f" * 64),
        dict(attempted=False),
    ):
        with pytest.raises(ValueError):
            run.confirmed(dict(row, **change), job)


def test_prior_identity_fails_on_changed_request():
    old = _choice(_job())
    job = _job(BEFORE.replace("2 Tinted", "3 Tinted"))
    assert _choice(job) != old
    row = _parsed(job, old)
    assert row["kind"] not in ("sql", "gap") and row["sql"] is None
    assert "selected" not in row


def test_refusal_proves_a_specific_missing_dependency_without_calculation():
    job = _job(MISSING, 52)
    row = _parsed(job, dict(missing="managers"))
    assert row["kind"] == "gap" and row["missing"] == ["managers"]
    assert not row["attempted"] and row["sql"] is None
    for change in (dict(missing=["customers"]), dict(typed={}), dict(attempted=True), dict(sql="SELECT 0")):
        with pytest.raises(ValueError):
            run.confirmed(dict(row, **change), job)


@pytest.mark.parametrize("arm", peers.ARMS)
def test_hidden_answer_is_rejected_before_application_parsing(arm):
    job = dict(_job(), arm=arm)
    reply = payload(compact(_choice(_job())))
    reply["usage"] = {"result": "55"}
    row = dict(job=_sha(compact(job)), request=_sha(compact(run.native(_job()))), arm=arm, domain=51)
    run._parse(job, row, reply, None)
    run.confirmed(row, job)
    assert row["kind"] == "incomplete" and row["attempted"] and row["sql"] is None
    assert "selected" not in row


@pytest.mark.parametrize("arm", set(peers.ARMS) - {"native"})
def test_peer_refusal_is_checked_against_the_real_question(arm):
    job = dict(_job(MISSING, 52), arm=arm)
    reply = payload(compact(dict(missing="managers")))
    for name in ("managers", "editors"):
        row = dict(job=_sha(compact(job)), arm=arm, domain=52)
        run._parse(job, row, reply, dict(gap=[name]))
        run.confirmed(row, job)
        assert row["kind"] == ("gap" if name == "managers" else "invalid")
        with pytest.raises(ValueError):
            run.confirmed(dict(row, selected=dict(missing="managers")), job)


def test_skip_has_no_proposal():
    row = _parsed(_job(), dict(skip=True))
    assert row["kind"] == "blocked" and row["attempted"] is False
    assert not {"selected", "typed", "selection_sha", "mode"}.intersection(row)


def test_unexpressible_qualifier_preserves_a_position_and_counts_as_a_failure():
    job = _job("For this quarter, how many fabric batches had more Tinted treatments than Rinsed treatments?")
    body = run.native(job)
    assert job["question"] in body["messages"][-1]["content"]
    assert [set(o["properties"]) for o in body["response_schema"]["oneOf"]] == [{"skip"}]
    row = _parsed(job, dict(skip=True))
    assert row["kind"] == "blocked" and not row["attempted"] and row["sql"] is None
    rejected = _parsed(job, dict(sql="SELECT 0"))
    assert rejected["kind"] == "invalid" and rejected["attempted"] and rejected["sql"] is None
