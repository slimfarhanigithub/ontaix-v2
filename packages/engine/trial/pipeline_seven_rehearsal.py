"""A rehearsal of the hosted comparison on the spent bank of the second multistage study.

The questions, references and populations of that study are published, so a rehearsal measures
the harness and nothing blind: all five configurations, all 90 positions, the same calls,
markers, decisions and grading as the comparison itself. Its figures are no result of the
comparison and are never mixed with one.
"""

from __future__ import annotations

from pathlib import Path

from trial import pipeline_seven as seven
from trial import pipeline_seven_model as hosted
from trial import pipeline_seven_score as score
from trial import pipeline_six_inputs as spent
from trial.end_to_end import require
from trial.pipeline_seven_local import Local
from trial.postgres_load import _sha as _digest


def jobs() -> list[dict]:
    """The 90 positions of the spent bank, in its registered order."""
    return spent.registered()[0]


def pins(peers: seven.Peers) -> dict:
    """The first requests of the hosted configurations for the spent bank."""
    listed = jobs()
    return seven.seal(listed, seven.templates(listed, peers))


def generate(
    out: Path, peers: seven.Peers, send: hosted.Send, ledger: hosted.Ledger, limit: int | None = None
) -> int:
    return seven.generate(out, jobs(), pins(peers), peers, send, ledger, limit)


def collect(out: Path, peers: seven.Peers) -> list[dict]:
    listed = jobs()
    saved = hosted._load(out / "requests.json")
    require(saved["jobs"] == seven.seal(listed, saved["order"])["jobs"])
    return seven.collect(out, listed, saved, peers)


def regrade(out: Path, rows: list[dict]) -> tuple[list[dict], list[str]]:
    """Saved decisions of a rehearsal under the rules of this harness, without a model call and
    without running a configuration again. The last output of a framework position is decided
    again by the common decision, so a statement the admission admits is scored; every name of
    a refusal is read as the grading reads it; a position with a cut reply and no known attempt
    has an unknown attempt. Earlier replies are not decided again and no reply is replaced.
    Gives the records and, for each one that changed, what changed."""
    listed = jobs()
    require(len(rows) == len(listed) == 90)
    done, notes = [], []
    for i, (job, old) in enumerate(zip(listed, rows, strict=True)):
        require(old["job"] == hosted.identity(job))
        new = dict(old)
        if old["kind"] != "error":
            calls = hosted.exchanges(out, i, job)["calls"]
            texts = [hosted.content(c["reply"]) for c in calls]
            last = texts[-1]
            if job["arm"] != "native" and last is not None and old["kind"] != "incomplete":
                # The output of a framework is its last reply, up to the stop mark of its handler.
                found = [t for t in (last, last.partition("\nSQLResult:")[0]) if _digest(t) == old["digest"]]
                require(bool(found))
                decision = seven.peer_decision(job, found[0])
                new.update(kind=decision.kind, sql=decision.sql, missing=list(decision.missing))
                new["attempted"] = bool(old["attempted"]) or decision.attempted
            new["missing"] = list(seven.named(job, new["missing"]))
            cut = any(c["reply"] is not None and t is None for c, t in zip(calls, texts, strict=True))
            if cut and not new["attempted"]:
                new["attempted"] = None
        changed = [k for k in ("kind", "sql", "missing", "attempted") if new[k] != old[k]]
        if changed:
            where = f"{i + 1} {job['arm']} {job['domain']}/{job['index']}"
            notes.append(
                where + ": " + ", ".join(f"{k} {old[k]!r} -> {new[k]!r}" for k in changed if k != "sql")
            )
        done.append(new)
    seven.confirm_all(listed, done)
    return done, notes


def locked_inputs(order: list[str], raw: str, digest: str) -> tuple:
    """The inputs of the offline replay of a rehearsal: its saved decisions, bound to its first
    requests, with the published names and targets of the spent bank."""
    return inputs(score.locked(jobs(), order, raw, digest))


def inputs(rows: list[dict]) -> tuple:
    """The rows with the published names and targets of the spent bank."""
    listed = jobs()
    seven.confirm_all(listed, rows)
    return listed, rows, spent.refusals(), *spent.targets()


def local(rows: list[dict]) -> tuple[dict, dict, dict]:
    """Both scoring passes on SQLite, and the table of the configurations."""
    listed, rows, gaps, primary, extra = inputs(rows)
    reader = Local(spent.population)
    try:
        result, stress = score.grade(listed, rows, gaps, primary, extra, reader.execute)
    finally:
        reader.close()
    return result, stress, score.table(rows, result, stress)
