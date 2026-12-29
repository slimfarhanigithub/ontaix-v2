"""Exercise five installed language frameworks offline, without a provider or a database."""

from __future__ import annotations

import argparse
import os
import subprocess
import tempfile
from collections.abc import Iterator
from pathlib import Path
from time import perf_counter_ns

from ontaix_engine.provider_json import decode_response
from trial import concise_requests
from trial.candidate_adapter import assess
from trial.candidate_preflight import Probe
from trial.framework_inputs import ADDITIONAL, ARMS, bank, digest, fingerprint
from trial.meter_requests import command
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact
from trial.suggestion_protocol import ENGINE

PINS = {"haystack": "3.6.0", "pydantic_ai": "2.82.0"}
SCRIPTS = {"haystack": "haystack_sql_peer.py", "pydantic_ai": "pydantic_sql_peer.py"}
SYSTEM = "Write one Trino SQL query for the authorized schema. Follow the supplied answer format."


def payload(raw: str) -> dict:
    return dict(choices=[dict(message=dict(role="assistant", content=raw), finish_reason="stop")])


def read_peer(output: str) -> dict:
    """Same transport formatting used by the two original SQL peers."""
    text = output.strip().removeprefix("SQLQuery:").strip()
    if text.startswith("```") and text.endswith("```"):
        text = text.removeprefix("```sql").removeprefix("```").removesuffix("```").strip()
    if text.startswith("REFUSE:") and "SELECT" not in output.upper() and "SQLResult:" not in output:
        return dict(gap=[text[7:].strip()])
    return dict(sql=text.rstrip(";")) if text else dict(failed="blank")


def body(job: dict, *, profile=concise_requests) -> dict:
    _check(job["arm"] in ADDITIONAL and not job["skip"])
    packet = profile.peer(job, weekly=True)
    user = "Schema\n" + packet["context"] + "\n\nRequest\n" + packet["question"]
    request = dict(messages=[dict(role="system", content=SYSTEM), dict(role="user", content=user)])
    profile.validate(job, request, weekly=True)
    return request


def unpack(record: dict, index: str, job: dict, reply: str, *, profile=concise_requests) -> dict:
    first, last = body(job, profile=profile)["messages"]
    _check(
        record
        == dict(
            id=index,
            version=PINS[job["arm"]],
            system=first["content"],
            user=last["content"],
            output=reply,
            calls=1,
            error=None,
        )
    )
    return read_peer(record["output"])


def exchange(
    arm: str, probes: list[Probe], interpreters: dict[str, Path], *, profile=concise_requests
) -> Iterator[tuple[dict, dict | None]]:
    _check(arm in ARMS and all(p.job["arm"] == arm and not p.job["skip"] for p in probes))
    if arm == "native":
        for p in probes:
            yield profile.own(p.job, weekly=True), None
        return
    lines = []
    for i, p in enumerate(probes):
        packet = profile.peer(p.job, weekly=True)
        if arm in ADDITIONAL:
            del packet["arm"]
            lines.append(compact(dict(id=str(i), reply=p.raw, **packet)))
        else:
            lines.extend((compact(packet), compact(dict(text=p.raw))))
    if arm in ADDITIONAL:
        cmd = [
            str(interpreters[arm].resolve()),
            "-I",
            "-B",
            "-X",
            "utf8",
            str(Path(__file__).with_name(SCRIPTS[arm])),
        ]
    else:
        cmd = command()
    env = {
        k: v for k, v in os.environ.items() if k.upper() in {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP"}
    }
    env.update(PYTHONUTF8="1", OTEL_SDK_DISABLED="true", DO_NOT_TRACK="1")
    with tempfile.TemporaryDirectory() as home:
        env.update(HOME=home, USERPROFILE=home)
        run = subprocess.run(
            cmd,
            cwd=ENGINE,
            env=env,
            encoding="utf-8",
            timeout=180,
            check=True,
            input="\n".join(lines) + "\n",
            capture_output=True,
        )
    stream = iter(decode_response(line) for line in run.stdout.splitlines())
    for i, p in enumerate(probes):
        if arm in ADDITIONAL:
            parsed = unpack(next(stream), str(i), p.job, p.raw, profile=profile)
            yield body(p.job, profile=profile), parsed
        else:
            request = next(stream)["request"]
            profile.validate(p.job, request, weekly=True)
            yield request, next(stream)
    _check(next(stream, None) is None)


def measure(arm: str, reverse: bool, interpreters: dict[str, Path]):
    groups = bank()[::-1] if reverse else bank()
    probes = [group[arm] for group in groups]
    begin = perf_counter_ns()
    messages = list(exchange(arm, probes, interpreters))
    elapsed = perf_counter_ns() - begin
    yield dict(arm=arm, reverse=reverse, bank=digest(), exchange_ns=elapsed)
    for group, p, (request, parsed) in zip(groups, probes, messages, strict=True):
        start = perf_counter_ns()
        result = assess(p.job, payload(p.raw), parsed, derived=True, additional_peers=True)
        duration = perf_counter_ns() - start
        _check(result.digest == _sha(p.raw))
        yield dict(
            key=fingerprint(group),
            request=_sha(compact(request)),
            size=len(compact(request).encode()),
            raw=result.digest,
            kind=result.kind,
            attempted=result.attempted,
            decision=_sha(compact([result.sql, result.missing])),
            assessment_ns=duration,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arm in ADDITIONAL:
        parser.add_argument("--" + arm, type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--digest", required=True)
    args = parser.parse_args()
    _check(digest() == args.digest)
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        for reverse in (False, True):
            for arm in ARMS[::-1] if reverse else ARMS:
                for record in measure(arm, reverse, vars(args)):
                    out.write(compact(record) + "\n")
                out.flush()
                print(arm, reverse, len(bank()), flush=True)


if __name__ == "__main__":
    main()
