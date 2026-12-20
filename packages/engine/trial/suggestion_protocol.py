"""Re-render the isolated comparison templates and verify the sealed request set."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from ontaix_engine.provider_json import decode_response
from trial.suggestion_catalog import QUESTION, ROOT, check, compact, digest, measure, schedule

PROMPTS = "252f38aac4998ac7b2239fb8ef8c15d14ffe0542c372d1bb1bdd118b47e2222a"
ENGINE = Path(__file__).resolve().parents[1]


def peer_command() -> list[str]:
    path = ROOT.parents[3] / ".engine/market-compare"
    interpreter = path / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    return [str(interpreter), "-B", "-m", "trial.suggestion_rankers"]


def peer_environment() -> dict[str, str]:
    allowed = {"PATH", "SYSTEMROOT", "TEMP", "TMP", "WINDIR", "LOCALAPPDATA", "APPDATA", "USERPROFILE"}
    return {**{k: v for k, v in os.environ.items() if k.upper() in allowed}, "PYTHONUTF8": "1"}


def verify_prompts(jobs: list[dict], prompts: list[dict]) -> None:
    check(len(jobs) == 36)
    verify_context(jobs, prompts, PROMPTS, 5000)


def verify_context(jobs: list[dict], prompts: list[dict], expected: str, byte_limit: int) -> None:
    check(len(jobs) == len(prompts) and digest(compact(prompts)) == expected)
    for job, body in zip(jobs, prompts, strict=True):
        texts = "\n".join(m["content"] for m in body["messages"])
        check(texts.count(QUESTION) == 1)
        check(all(texts.count(s) == 1 for s in job["documents"]))
        places = [texts.index(s) for s in job["documents"]]
        check(places == sorted(places))
        check(set(body) <= {"messages", "response_format"} and len(compact(body)) < byte_limit)


def render(jobs: list[dict]) -> list[dict]:
    prompts = render_templates(jobs)
    verify_prompts(jobs, prompts)
    return prompts


def render_templates(jobs: list[dict]) -> list[dict]:
    result = subprocess.run(
        peer_command() + ["--render"],
        input="".join(compact(job) + "\n" for job in jobs),
        capture_output=True,
        encoding="utf-8",
        env=peer_environment(),
        cwd=ENGINE,
        timeout=90,
        check=True,
    )
    return [decode_response(x)["request"] for x in result.stdout.splitlines()]


def compare_prompts(prompts: list[dict], events: list[dict]) -> None:
    check(len(prompts) == 36 and len(events) == 84)
    check([digest(compact(p)) for p in prompts] == [e["prompt_sha256"] for e in events[12::2]])


def check_transports() -> None:
    """Check template parity, zero-based mapping and LlamaIndex score ordering offline."""
    jobs = schedule(measure())
    from trial.suggestion_study import load_calls

    prompts = render(jobs)
    compare_prompts(prompts, load_calls())
    verify_mappings(jobs, prompts)


def verify_mappings(jobs: list[dict], prompts: list[dict]) -> None:
    lines = []
    for job in jobs:
        text = (
            "Doc: 2, Relevance: 7\nDoc: 15, Relevance: 10"
            if job["arm"] == "llamaindex"
            else compact(dict(ranked_document_ids=list(range(16))))
        )
        lines.extend([compact(job), compact(dict(text=text))])
    result = subprocess.run(
        peer_command(),
        input="\n".join(lines) + "\n",
        capture_output=True,
        encoding="utf-8",
        env=peer_environment(),
        cwd=ENGINE,
        timeout=90,
        check=True,
    )
    rows = [decode_response(line) for line in result.stdout.splitlines()]
    check(len(rows) == 2 * len(jobs))
    for job, prompt, sent, got in zip(jobs, prompts, rows[::2], rows[1::2], strict=True):
        check(sent == dict(request=prompt))
        check(got.get("ids") == ([14, 1] if job["arm"] == "llamaindex" else list(range(16))))


if __name__ == "__main__":
    check_transports()
    print("All 36 request templates and adapter mappings match.")
