"""Audit fresh and reverse-order paired calendar controls against the original pin."""

from __future__ import annotations

import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from trial.calendar_engines import PASSES, VERSIONS, classify, registered
from trial.holdout_requests import verified
from trial.postgres_load import _check, _sha
from trial.rolling_policy_replay import ARCHIVE as PRIOR
from trial.rolling_policy_replay import PIN
from trial.typed_stats import _timings

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/calendar-engines"
ARCHIVE = "6ad733fb3d9e810038099e542ecdaafe24f048c3e97f7ea44fd4d2f6595a5593"


def result(engine: str, a: dict, expected: int) -> tuple[str, int | None]:
    if a["error"]:
        _check(not a["rows"] and isinstance(a["error"], str))
        return "error", None
    rows = a["rows"]
    if len(rows) != 1 or len(rows[0]) != 1:
        return "invalid", None
    (kind, text) = rows[0][0]
    if engine == "postgres":
        if kind != "str":
            return "invalid", None
        value = text
    elif kind == "Decimal":
        value = Decimal(text)
    elif kind == "int":
        value = int(text)
    else:
        return "invalid", None
    return classify([[value]], expected)


def replay() -> dict:
    protocol = (ROOT / "protocol.md").read_text(encoding="utf-8")
    _check(PIN in protocol and PRIOR in protocol)
    stream = iter(map(json.loads, verified("controls.jsonl", ARCHIVE, folder=ROOT).splitlines()))
    items = registered()
    report: dict = dict(
        cases=sum(len(item[-1]) for item in items),
        rows=sum(len(item[2]) for item in items),
        statements=len({sql for item in items for _, sql, _ in item[-1]}),
    )
    samples: dict[str, dict] = {}
    for phase in PASSES:
        for engine, version in VERSIONS.items():
            responses = samples.setdefault(engine, {})
            times = []
            counts: Counter[str] = Counter()
            for d, s, _, source, statements in items:
                row = next(stream)
                _check(
                    (row["engine"], row["version"], row["phase"], row["domain"], row["seed"], row["source"])
                    == (engine, version, phase, d, s, source)
                )
                _check(set(row["answers"]) == {k for k, _, _ in statements})
                for k, sql, expected in statements:
                    a = row["answers"][k]
                    _check(a["sql"] == _sha(sql) and type(a["ns"]) is int and a["ns"] > 0)
                    verdict, value = result(engine, a, expected)
                    times.append(a["ns"] / 1e6)
                    counts[verdict] += 1
                    responses.setdefault(f"{d}-{s}-{k}", {})[phase] = dict(
                        expected=expected, verdict=verdict, value=value, error=a["error"]
                    )
            report.setdefault(engine, dict(version=version))[phase] = dict(
                verdicts=counts, read_ms=_timings(times)
            )
    _check(next(stream, None) is None)
    for engine, pairs in samples.items():
        _check(len(pairs) == report["cases"])
        incomplete = {
            k: p for k, p in pairs.items() if any(p[phase]["verdict"] != "correct" for phase in PASSES)
        }
        report[engine].update(stable_correct=len(pairs) - len(incomplete), incomplete=incomplete)
    return report


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, allow_nan=False))
