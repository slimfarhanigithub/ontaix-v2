"""Reproduce the separate scalar confirmation on unchanged materialized releases."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from trial import paired_benchmark, placement_comparison
from trial import scope_release as study
from trial.evidence_json import read_object
from trial.release_replay import Score, replay

FILE = paired_benchmark.ROOT / "scalar-scope.json"
DIGEST = "7c678748d09ab03107dbd922a85db852f45c9efdeb24e7387564e24bb66da48e"
PROTOCOL = "4d7c8536e5d2c3db2fe909ca1717f41291865c01feb9529b5c0c27a75d25d2e1"


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _check(ok: bool) -> None:
    if not ok:
        raise ValueError("Inconsistent scalar confirmation.")


def load() -> dict:
    raw = FILE.read_text(encoding="utf-8")
    _check(_hash(raw) == DIGEST)
    return read_object(FILE.name, raw)


def _inputs(name: str, data: dict, prior: dict) -> None:
    fixture = study.FIXTURES[name]
    _check(_hash(data["system"]).startswith("df7d096ab26b536e"))
    _check(data["candidate"] == study.system("native_candidate", data["system"]))
    _check(data["extra"] == study.extra(name, "native"))
    _check(data["questions"] == fixture.QUESTIONS and data["gaps"] == fixture.GAPS)
    path = fixture.__file__
    digest = data["fixture_sha256"]
    if name == "depot":
        # Ruff joined adjacent string literals in A12 and A13 after measurement.
        # Pin both files. The archive keeps the original digest.
        _check(digest == "5002f5b61b59ec83813c2489931e9b250e8ff4ba45b1370e672523741717727b")
        digest = "d7391537af00157715281ba56e3181e7a01d482ee160e8bdf7bf0efc7d910ec7"
    if path is None or _hash(Path(path).read_text(encoding="utf-8")) != digest:
        raise ValueError("Changed scope fixture.")
    _check(data["catalogs"] == [c.model_dump(mode="json") for c in study.catalogs(name)])
    _check(len(data["contexts"]) == 1)
    if name != "depot":
        old = prior[name]
        _check(data["contexts"] == old["contexts"][1:] and data["populations"] == old["populations"])
        _check(data["catalogs"] == old["catalogs"][1:])
        prompts = {
            (r["pass"], r["id"]): r["prompt_sha256"]
            for r in old["observations"]
            if r["arm"] == "native_linked"
        }
        _check(
            all(
                prompts[r["pass"], r["id"]] == r["prompt_sha256"]
                for r in data["observations"]
                if r["arm"] == "native"
            )
        )
    for seed, record in zip(study.seeds(name), data["populations"], strict=True):
        rows = study.records(name, seed)
        _check(record["seed"] == seed and record["n"] == len(rows))
        _check(record["nulls"] == [sum(v is None for v in column) for column in zip(*rows, strict=True)])
        _check(record["view_body"] == _hash(study.view_body(name, seed)))


def audit(data: dict) -> dict[tuple[str, str, str], Score]:
    _check(_hash("\n".join(data["protocol"])) == PROTOCOL)
    _check("\n".join(data["protocol"][1:3]) == study.HINT)
    _check(set(data["sets"]) == set(study.FIXTURES))
    _check(json.dumps(data, sort_keys=True) == json.dumps(load(), sort_keys=True))
    prior = placement_comparison.load()["sets"]
    scores = {}
    for name, fixture in study.FIXTURES.items():
        case = data["sets"][name]
        _inputs(name, case, prior)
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
            system=study.system,
            glossary=lambda arm, n=name: study.extra(n, arm),
        )
        if name == "depot":
            _check(case["extras"] == [])
        else:
            placement_comparison.diagnostics(name, case)
        for (arm, part), result in pairs.items():
            scores[name, arm, part] = result
    return scores


if __name__ == "__main__":
    from trial.scope_decision import criteria

    archive = load()
    summary = audit(archive)
    for name in study.FIXTURES:
        case = archive["sets"][name]
        extra = placement_comparison.diagnostics(name, case) if name != "depot" else []
        for arm in study.arms(name):
            s = summary[name, arm, "standard"]
            t = s.totals
            boundary = summary[name, arm, "boundary"]
            print(
                f"{name} {arm} exact {t.exact}/32 stable {s.stable}/16 "
                f"wrong {t.wrong} false refusals {t.false_refusals} blocked {t.unavailable} "
                f"boundary {boundary.totals.exact}/32 stable {boundary.stable}/16 "
                f"required refusals {t.declined}/8 named {t.terms}/8 median {t.median_ms:.1f} ms "
                f"EUR {t.estimated_eur:.6f}"
            )
            cells = [ok for row, ok in extra if row["arm"] == arm]
            if cells:
                print(f"  diagnostic matches {sum(cells)}/{len(cells)} checked cells")
    result = criteria(archive["sets"])
    print("All requirements met", all(result.values()))
    print("Failed requirements", [key for key, passed in result.items() if not passed])
