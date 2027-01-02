"""The working files of a run of the thirteenth comparison: the body of every request is written
before it is sent, and the transcript holds the text of every reply of every configuration, on
calls made here with a stand-in for the deployment."""

import json

import pytest

from trial import pipeline_seven_model as hosted
from trial import pipeline_seventeen_study as study
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact

JOBS = [
    dict(arm="native", domain=81, index=1, question="first question", repeat=False),
    dict(arm="haystack", domain=83, index=2, question="second question", repeat=True),
]


def _reply(text: str, finish: str = "stop") -> dict:
    return {
        "choices": [{"finish_reason": finish, "index": 0, "message": {"role": "assistant", "content": text}}],
        "usage": {"prompt_tokens": 11, "completion_tokens": 3},
    }


def _request(text: str) -> dict:
    return hosted.body([{"role": "user", "content": text}])


def _rows() -> list[dict]:
    return [
        dict(
            job=hosted.identity(job),
            arm=job["arm"],
            domain=job["domain"],
            index=job["index"],
            repeat=job["repeat"],
        )
        for job in JOBS
    ]


def _run(folder, send) -> None:
    recorded = study.Recorded(folder, send)
    ledger = hosted.Ledger(1.0)
    first = hosted.Position(folder, 0, JOBS[0], recorded, ledger)
    first.open()
    first(_request("plan please"))
    first(_request("repair please"))
    first(_request("last try"))
    first.close()
    second = hosted.Position(folder, 1, JOBS[1], recorded, ledger)
    second.open()
    second(_request("framework call"))
    second.close()


def test_every_request_is_written_before_it_is_sent_and_every_reply_is_kept(tmp_path):
    seen: list[dict] = []

    def send(request: dict) -> dict:
        lines = (tmp_path / study.REQUESTS).read_text(encoding="utf-8").splitlines()
        assert json.loads(lines[-1]) == dict(request=_sha(compact(request)), body=request)
        assert len(lines) == len(seen) + 1
        seen.append(request)
        if len(seen) == 2:
            raise hosted.Unanswered("http_400")
        return _reply(f"answer {len(seen)}", "length" if len(seen) == 3 else "stop")

    _run(tmp_path, send)
    digest = study.transcripts(tmp_path, JOBS, _rows())
    raw = (tmp_path / study.TRANSCRIPTS).read_text(encoding="utf-8")
    assert _sha(raw) == digest
    lines = [json.loads(line) for line in raw.splitlines()]
    assert [(r["position"], r["arm"], r["domain"], r["index"], r["call"]) for r in lines] == [
        (0, "native", 81, 1, 0),
        (0, "native", 81, 1, 1),
        (0, "native", 81, 1, 2),
        (1, "haystack", 83, 2, 0),
    ]
    assert [r["body"] for r in lines] == seen
    assert [r["request"] for r in lines] == [_sha(compact(r)) for r in seen]
    # A reply cut by its length keeps its text; a request with no reply keeps its error.
    assert [r["text"] for r in lines] == ["answer 1", None, "answer 3", "answer 4"]
    assert [r["finish"] for r in lines] == ["stop", None, "length", "stop"]
    assert [r["error"] for r in lines] == [None, "http_400", None, None]
    assert lines[0]["tokens"] == [11, 3] and lines[1]["tokens"] == [0, 0]
    assert lines[3]["repeat"] is True
    # The working files are not capture files: the bound record of the captures ignores them.
    assert study.REQUESTS not in hosted.captures(tmp_path) and study.TRANSCRIPTS not in hosted.captures(
        tmp_path
    )
    assert hosted.started(tmp_path) == 2
    # A second collection writes the same transcript again.
    assert study.transcripts(tmp_path, JOBS, _rows()) == digest


def test_a_request_whose_body_cannot_be_written_is_not_sent(tmp_path):
    (tmp_path / study.REQUESTS).mkdir()
    sent = []
    recorded = study.Recorded(tmp_path, lambda request: sent.append(request) or _reply("x"))
    with pytest.raises(OSError):
        recorded(_request("never sent"))
    assert sent == []


def test_the_recorder_lets_the_deployment_prove_it_can_be_asked(tmp_path):
    class Ready:
        asked = 0

        def __call__(self, request: dict) -> dict:
            return _reply("x")

        def ready(self) -> None:
            self.asked += 1

    deployment = Ready()
    hosted.ready(study.Recorded(tmp_path, deployment))
    assert deployment.asked == 1


def test_a_request_body_holds_no_header_and_no_token(tmp_path):
    _run(tmp_path, lambda request: _reply("ok"))
    study.transcripts(tmp_path, JOBS, _rows())
    for name in (study.REQUESTS, study.TRANSCRIPTS):
        text = (tmp_path / name).read_text(encoding="utf-8")
        assert "Authorization" not in text and "Bearer" not in text
    for line in (tmp_path / study.REQUESTS).read_text(encoding="utf-8").splitlines():
        assert set(json.loads(line)["body"]) <= {
            "model",
            "messages",
            "max_completion_tokens",
            "reasoning_effort",
            "response_format",
        }


def test_a_changed_request_body_is_refused(tmp_path):
    _run(tmp_path, lambda request: _reply("ok"))
    path = tmp_path / study.REQUESTS
    first, *rest = path.read_text(encoding="utf-8").splitlines()
    record = json.loads(first)
    record["body"]["messages"][0]["content"] = "something else"
    path.write_text("\n".join([json.dumps(record), *rest]) + "\n", encoding="utf-8")
    with pytest.raises(ValueError):
        study.transcripts(tmp_path, JOBS, _rows())
