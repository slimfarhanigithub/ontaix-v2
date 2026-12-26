"""Replay the transit answers and the frozen scalar instruction decision offline."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from statistics import median

from trial import paired_benchmark, route_holdout, route_release
from trial.evidence_json import read_object
from trial.release_replay import Score, replay

FILE = paired_benchmark.ROOT / "fares.json"
DIGEST = "25b1aafe1c852b59c2a83f49f94ea9af0c6e3e25c4322837ad8794753431f8e2"
ARMS = route_release.ARMS
SEEDS = (*route_holdout.SEEDS, *route_holdout.BOUNDARY_SEEDS)
WHOLE = {f"A{i:02}" for i in range(1, 7)}
SUPPORTED = set(route_holdout.QUESTIONS) - set(route_holdout.GAPS)


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _check(ok: bool) -> None:
    if not ok:
        raise ValueError("Inconsistent transit experiment.")


def load() -> dict:
    raw = FILE.read_text(encoding="utf-8")
    _check(_hash(raw) == DIGEST)
    return read_object(FILE.name, raw)


def _inputs(data: dict) -> None:
    _check(data["glossary_prefix"].startswith(route_release.SUM_RULE))
    _check(
        _hash("\n".join(data["protocol"]))
        == "42d98c8e712ac5f118e79642f27317c4344813c5a41b2045c17e08cbf16964bd"
    )
    _check(_hash(data["system"]).startswith("df7d096ab26b536e"))
    _check(
        data["candidate"]
        == route_release.system("native_candidate", data["system"])
        == data["system"] + "\n" + data["protocol"][1]
    )
    path = route_holdout.__file__
    if path is None or _hash(Path(path).read_text(encoding="utf-8")) != data["fixture_sha256"]:
        raise ValueError("Transit fixture changed.")
    _check(data["questions"] == route_holdout.QUESTIONS and data["gaps"] == route_holdout.GAPS)
    _check(data["definitions"] == [list(v) for v in route_holdout.MEASURES.values()])
    _check(data["catalogs"] == [route_release.catalog().model_dump(mode="json")])
    _check(len(data["contexts"]) == 1 and isinstance(data["contexts"][0], str))
    _check(len(data["populations"]) == len(SEEDS))
    for seed, record in zip(SEEDS, data["populations"], strict=True):
        fares = route_holdout.rows(seed)
        _check(record["seed"] == seed and record["n"] == len(fares))
        _check(record["counts"] == [sum(row[5] == state for row in fares) for state in ("P", "V")])
        _check(record["view_body"] == _hash(route_release.view_body(seed)))


def audit(data: dict) -> dict[tuple[str, str], Score]:
    _inputs(data)
    gold: list[dict[str, int | None]] = [dict(route_holdout.expected(seed)) for seed in SEEDS]
    scores = replay(
        data,
        ARMS,
        route_holdout.QUESTIONS,
        (route_release.catalog(),),
        lambda _: 0,
        lambda _: route_holdout.GAPS,
        route_release.REF,
        gold,
        system=route_release.system,
    )
    _check(json.dumps(data, sort_keys=True) == json.dumps(load(), sort_keys=True))
    return scores


def criteria(rows: list[dict]) -> dict[str, bool]:
    """Compare matched passes after audit. A single new control error is disqualifying."""

    def by_arm(arm: str) -> dict[tuple[str, str], dict]:
        group = [r for r in rows if r["arm"] == arm]
        out = {(r["pass"], r["id"]): r for r in group}
        _check(
            len(group) == len(out) == 40
            and set(out) == {(p, q) for p in ("forward", "reverse") for q in route_holdout.QUESTIONS}
        )
        return out

    old, new = by_arm("native"), by_arm("native_candidate")
    checks = {
        "refusals": all(
            "gap" in r and "sql" not in r and r["verdict"] == "correct"
            for (_, q), r in new.items()
            if q in route_holdout.GAPS
        ),
        "time": median(r["ms"] for r in new.values()) < 1.25 * median(r["ms"] for r in old.values()),
    }
    for part, field, values, seeds in (
        ("standard", "verdict", "answers", route_holdout.SEEDS),
        ("boundary", "boundary_verdict", "boundary", route_holdout.BOUNDARY_SEEDS),
    ):
        gold = [route_holdout.expected(seed) for seed in seeds]
        for name, ids in (("all", SUPPORTED), ("whole", WHOLE)):
            wins = [
                {k for k, r in arm.items() if k[1] in ids and r[field] == "correct"} for arm in (old, new)
            ]
            stable = [{q for p, q in w if p == "forward" and ("reverse", q) in w} for w in wins]
            checks[f"{part}_{name}_exact"] = len(wins[1]) > len(wins[0])
            checks[f"{part}_{name}_stable"] = len(stable[1]) > len(stable[0])
        controls = [k for k in old if k[1] in SUPPORTED - WHOLE]
        checks[f"{part}_controls"] = all(
            (old[k][field] != "correct" or new[k][field] == "correct")
            and (new[k][field] != "false_refusal" or old[k][field] == "false_refusal")
            and all(
                value == gold[i][k[1]] or (bool(old[k][values]) and old[k][values][i] != gold[i][k[1]])
                for i, value in enumerate(new[k][values])
            )
            for k in controls
        )
    return checks


def load_diagnostic() -> dict:
    path = paired_benchmark.ROOT / "fares-diagnostic.json"
    raw = path.read_text(encoding="utf-8")
    _check(_hash(raw) == "d4faf55df99c14416df7a0c1765d929aa3a6ab32ce9fc6d3352769c220bd7af3")
    return read_object(path.name, raw)


def diagnostic_results(data: dict, diagnostic: dict) -> list[tuple[dict, bool]]:
    """Compare the same supported drafts on a separate post-trial population."""
    _check(diagnostic["n"] == len(route_release.DIAGNOSTIC))
    _check(diagnostic["view_body"] == _hash(route_release.diagnostic_view()))
    gold = route_release.diagnostic_expected()
    supported = [r for r in data["observations"] if r["times"]]
    result = []
    for row, cell in zip(supported, diagnostic["observations"], strict=True):
        turn, prompt, value, times = cell
        _check(row["id"] in gold and (turn, prompt) == (row["pass"], row["prompt_sha256"]))
        plan, read = times
        _check(type(plan) is type(read) is int and plan > 0 and read > 0 and type(value) is int)
        result.append((row, value == gold[row["id"]]))
    _check(json.dumps(diagnostic, sort_keys=True) == json.dumps(load_diagnostic(), sort_keys=True))
    return result


if __name__ == "__main__":
    archive = load()
    for (arm, part), score in audit(archive).items():
        totals = score.totals
        print(
            f"{arm} {part} first {score.first}/16 repeat {score.repeat}/16 both {score.stable}/16 "
            f"wrong {totals.wrong} false refusals {totals.false_refusals} blocked {totals.unavailable} "
            f"declined {totals.declined}/8 named gaps {totals.terms}/8 "
            f"median {totals.median_ms:.1f} ms EUR {totals.estimated_eur:.6f}"
        )
    print(criteria(archive["observations"]))
    extra = diagnostic_results(archive, load_diagnostic())
    for arm in ARMS:
        passed = [ok for row, ok in extra if row["arm"] == arm]
        print(f"{arm} diagnostic exact {sum(passed)}/{len(passed)} reads, {len(passed)}/32 attempts read")
