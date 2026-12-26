"""Audit the exact request schedule, effort settings and incremental spend."""

from trial import effort_requests as study
from trial import shape_rounds
from trial.effort_policy import screen
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact

PRIOR = 8.119578272100
LIMIT = 1.50


def verify_templates(jobs: list[dict]) -> list[dict]:
    return shape_rounds.verify_templates(jobs, api=study)


def verify(calls: list[dict], jobs: list[dict], *, peers: bool) -> list[dict]:
    return shape_rounds.verify(calls, jobs, peers=peers, api=study, screen=screen)


def revisions(jobs: list[dict], ends: list[dict]) -> list[dict]:
    return shape_rounds.revisions(jobs, ends, hints=study.hints)


def check_efforts(calls: list[dict], jobs: list[dict]) -> None:
    for event in calls:
        job = jobs[event["index"]]
        _check(event["effort"] == job["effort"])
        if event["action"] == "start":
            _check(event["setting_sha256"] == _sha(compact([event["prompt_sha256"], job["effort"], 1200])))
        else:
            tokens = event["reasoning"]
            _check(tokens is None or (type(tokens) is int and 0 <= tokens <= event["output"]))


def rounds(calls: list[dict], *, peers: bool) -> tuple[list, list, dict]:
    first, final, meters = shape_rounds.rounds(
        calls, peers=peers, api=study, screen=screen, prior=PRIOR, limit=LIMIT
    )
    initial = [j for j, _ in first]
    check_efforts(calls, initial + revisions(initial, [e for _, e in first]))
    return first, final, meters
