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
