"""Verify the definition placement comparison from recorded observations only."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from trial import paired_benchmark, placement_edges
from trial import placement_release as study
from trial.evidence_json import read_object
from trial.release_replay import ERRORS, Score, replay

FILE = paired_benchmark.ROOT / "placement.json"
DIGEST = "c9e009ad244a13449dca1d9ecc1f58209c2b6ff7db069e09c6054842dd397b2a"
PROTOCOL = "12536000192416f9ce058c9c80fbe5164185c284888702bd2882204bf085ee22"


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _check(ok: bool) -> None:
    if not ok:
        raise ValueError("Inconsistent placement study.")


def load() -> dict:
    raw = FILE.read_text(encoding="utf-8")
    _check(_hash(raw) == DIGEST)
    return read_object(FILE.name, raw)


def _inputs(name: str, data: dict) -> None:
    fixture = study.FIXTURES[name]
    _check(_hash(data["system"]).startswith("df7d096ab26b536e"))
    _check(data["glossary_prefix"] == study.rule(name) + study.PREFIX)
    _check(data["definitions"] == json.loads(json.dumps(study.terms(name))))
    _check(data["questions"] == fixture.QUESTIONS and data["gaps"] == fixture.GAPS)
    path = fixture.__file__
    if path is None or _hash(Path(path).read_text(encoding="utf-8")) != data["fixture_sha256"]:
        raise ValueError("Changed placement fixture.")
    _check(data["catalogs"] == [c.model_dump(mode="json") for c in study.catalogs(name)])
    _check(len(set(data["contexts"])) == len(data["contexts"]) == 2)
    for seed, record in zip(study.seeds(name), data["populations"], strict=True):
        rows = study.records(name, seed)
        _check(record["seed"] == seed and record["n"] == len(rows))
        _check(record["nulls"] == [sum(v is None for v in column) for column in zip(*rows, strict=True)])
        _check(record["view_body"] == _hash(study.view_body(name, seed)))


def diagnostics(name: str, data: dict) -> list[tuple[dict, bool]]:
    """Only score the same drafts with a recorded read on the primary populations."""
    eligible = [r for r in data["observations"] if r["times"]]
    result = []
    for (rows, expected), extra in zip(placement_edges.extra(name), data["extras"], strict=True):
        _check(extra["n"] == len(rows))
        _check(extra["view_body"] == _hash(study.render(name, rows)))
        for row, cell in zip(eligible, extra["observations"], strict=True):
            turn, prompt, value, times = cell
            _check(row["id"] in expected and (turn, prompt) == (row["pass"], row["prompt_sha256"]))
            plan, read = times
            _check(type(plan) is type(read) is int and plan > 0 and read >= 0)
            _check((read == 0) == (value == "rejected_plan"))
            _check(
                value is None
                or type(value) is int
                or value in ("shape", "noninteger", "rejected_plan", *ERRORS)
            )
            result.append((row, value == expected[row["id"]]))
    return result


def audit(data: dict) -> dict[tuple[str, str, str], Score]:
    """Check all four sets, six primary populations per set and supplementary observations."""
    _check(_hash("\n".join(data["protocol"])) == PROTOCOL)
    _check(set(data["sets"]) == set(study.FIXTURES))
    _check(json.dumps(data, sort_keys=True) == json.dumps(load(), sort_keys=True))
    scores = {}
    for name, fixture in study.FIXTURES.items():
        case = data["sets"][name]
        _inputs(name, case)
        gold: list[dict[str, int | None]] = [dict(fixture.expected(seed)) for seed in study.seeds(name)]
        pairs = replay(
            case,
            study.arms(name),
            fixture.QUESTIONS,
            study.catalogs(name),
            study.index,
            lambda _, f=fixture: f.GAPS,
            study.ref(name),
            gold,
            glossary=lambda arm, n=name: study.extra(n, arm),
        )
        diagnostics(name, case)
        for (arm, part), result in pairs.items():
            scores[name, arm, part] = result
    return scores


def changes(rows: list[dict], path: str, ids: set[str], field: str = "verdict") -> tuple[int, int]:
    """Count gains and losses for the same supported question on the same pass."""
    wins = []
    for arm in (path, path + "_linked"):
        eligible = [r for r in rows if r["arm"] == arm and r["id"] in ids]
        _check(
            len(eligible) == len(ids) * 2
            and {(r["pass"], r["id"]) for r in eligible}
            == {(p, q) for p in ("forward", "reverse") for q in ids}
        )
        wins.append({(r["pass"], r["id"]) for r in eligible if r[field] == "correct"})
    return len(wins[1] - wins[0]), len(wins[0] - wins[1])


if __name__ == "__main__":
    archive = load()
    summary = audit(archive)
    for name, fixture in study.FIXTURES.items():
        case = archive["sets"][name]
        extra = diagnostics(name, case)
        supported = set(fixture.QUESTIONS) - set(fixture.GAPS)
        for arm in study.arms(name):
            s = summary[name, arm, "standard"]
            t = s.totals
            boundary = summary[name, arm, "boundary"]
            print(
                f"{name} {arm} exact {t.exact}/32 stable {s.stable}/16 "
                f"wrong {t.wrong} declined {t.false_refusals} blocked {t.unavailable} "
                f"boundary {boundary.totals.exact}/32 stable {boundary.stable}/16 "
                f"required refusals {t.declined}/8 named {t.terms}/8 median {t.median_ms:.1f} ms "
                f"EUR {t.estimated_eur:.6f}"
            )
            cells = [ok for row, ok in extra if row["arm"] == arm]
            if cells:
                print(f"  diagnostic matches {sum(cells)}/{len(cells)} checked cells")
            if not study.index(arm):
                print("  linked gains and losses", changes(case["observations"], arm, supported))
