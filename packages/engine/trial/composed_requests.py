"""Render only the frozen development questions. No answer files or source rows."""

from ontaix_engine.analytics.calculation_planner import request
from trial import blind_requests
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact
from trial.typed_requests import release

ROOT = blind_requests.ROOT.parent / "composable-plans"


def schedule() -> list[dict]:
    protocol = (ROOT / "protocol.md").read_text(encoding="utf-8")
    _check(_sha(protocol) == "108100355a03d36ef30faf65e7c629efe9f93f8cadbef4c0580673f5b6eca50f")
    jobs = [dict(j, arm="composed") for j in blind_requests.schedule() if j["arm"] == "guided"]
    _check(len(jobs) == 52)
    return jobs


def render() -> list[dict]:
    bodies = []
    for job in schedule():
        r = release(job["domain"])
        body = request(job["question"], r)
        message = body["messages"][1]["content"]
        _check(message.count(job["question"]) == message.count(r.glossary()) == 1)
        _check(len(compact(body).encode()) < 5900)
        bodies.append(body)
    _check(_sha(compact(bodies)) == "80cd07aef0da5d8fc2a25dcb27f3924b8beeb16603a29d5b028ea4cde3ef1fa3")
    return bodies


if __name__ == "__main__":
    rendered = render()
    print(_sha((ROOT / "protocol.md").read_text(encoding="utf-8")))
    print(len(rendered), _sha(compact(rendered)), max(len(compact(item).encode()) for item in rendered))
