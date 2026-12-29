"""One additional structural proposal per archived stage rejection. No scoring inputs."""

from __future__ import annotations

from ontaix_engine.analytics.feedback import revision
from trial.ledger_requests import ROOT as EARLIER
from trial.ledger_requests import schedule as previous
from trial.ledger_score import CALLS, audit_spend, records
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact
from trial.typed_audit import check_calls
from trial.typed_requests import release

ROOT = EARLIER.parent / "calculation-feedback"
PROTOCOL = "c8200f743693eda7ebabbb5b733dd7b238044e1407a6192d34fd89d23c3aae12"


def verified(name: str, pin: str) -> str:
    content = (ROOT / name).read_text(encoding="utf-8")
    _check(_sha(content) == pin)
    return content


def schedule() -> list[dict]:
    verified("protocol.md", PROTOCOL)
    jobs = previous()
    events = list(records("calls.jsonl", CALLS))
    audit_spend(events)
    ends = check_calls(events, jobs, [])
    batch = []
    for job, end in zip(jobs, ends, strict=True):
        if job["arm"] == "composed" and "failed" in end["reply"]:
            _check(end["category"] in ("filter", "derive", "group", "window", "result"))
            batch.append(dict(job, stage=end["category"]))
    _check(len(batch) == 15)
    return batch


def render() -> list[dict]:
    bodies = [revision(j["question"], release(j["domain"]), j["stage"]) for j in schedule()]
    _check(all(len(compact(body).encode()) <= 5900 for body in bodies))
    _check(_sha(compact(bodies)) == "0c67af2551eceebfa334ebdbc47d5f31f14a5a5ff9bbfaedf48d8857708275ab")
    return bodies


if __name__ == "__main__":
    bodies = render()
    print(len(bodies), _sha(compact(bodies)), max(len(compact(body).encode()) for body in bodies))
