"""Developer controls for empty sums. No changes to the previously captured model SQL."""

from __future__ import annotations

import json

from trial.effort_policy import screen
from trial.effort_transfer import ROOT, references, sample
from trial.postgres_load import _check
from trial.program_replay import read, records, snapshot
from trial.typed_stats import _timings

PIN = "da695a82095a3bec1f72dd7a1be06d1c2a9997e7dcab3c8d421df5370cb689ab"

EXAMPLES = {
    "32-03": """WITH daily AS (
 SELECT orchard,visit_day,SUM(crates) AS weight,
 SUM(IF(action_code='H',net_cents,-net_cents)) AS net
 FROM memory.ops.field_visits GROUP BY orchard,visit_day
), ranked AS (
 SELECT net,DENSE_RANK() OVER (PARTITION BY orchard ORDER BY weight DESC) AS position_num FROM daily
)
SELECT COALESCE(SUM(net),0) FROM ranked WHERE position_num<=2""",
    "32-06": """WITH balances AS (
 SELECT orchard,visit_day,visit_id,SUM(net_cents) OVER (
 PARTITION BY orchard ORDER BY visit_day,visit_id ROWS UNBOUNDED PRECEDING) AS balance
 FROM memory.ops.field_visits
), peaks AS (
 SELECT orchard,balance,GREATEST(0,MAX(balance) OVER (
 PARTITION BY orchard ORDER BY visit_day,visit_id ROWS UNBOUNDED PRECEDING)) AS peak
 FROM balances
), losses AS (
 SELECT orchard,MAX(peak-balance) AS loss FROM peaks GROUP BY orchard
)
SELECT COALESCE(SUM(loss),0) FROM losses""",
    "33-03": """WITH daily AS (
 SELECT studio,session_day,SUM(fee_cents) AS net FROM memory.ops.sessions GROUP BY studio,session_day
), balances AS (
 SELECT studio,SUM(net) OVER (PARTITION BY studio ORDER BY session_day ROWS UNBOUNDED PRECEDING) AS balance
 FROM daily
), spans AS (
 SELECT studio,GREATEST(0,MAX(balance))-LEAST(0,MIN(balance)) AS span_cents
 FROM balances GROUP BY studio
)
SELECT COALESCE(SUM(span_cents),0) FROM spans""",
}


def queries(d: int, k: int) -> list:
    result = []
    for key, statement in EXAMPLES.items():
        if int(key[:2]) != d:
            continue
        _check(screen(statement, d) is None)
        result.append(("control", key, statement))
    return result


def report() -> dict:
    seen: set[str] = set()
    stream = records("empty.jsonl", PIN, seen, root=ROOT)
    values: dict[str, list] = {}
    times = []
    for d in (32, 33):
        for k in range(8):
            row = next(stream)
            _check(row["key"] == k)
            snapshot(row, d, *sample(d, k), seen)
            truth = references(d, k)
            for path, key, sql in queries(d, k):
                row = next(stream)
                _check((row["domain"], row["key"], row["path"], row["id"]) == (d, k, path, key))
                times.append(read(row, sql, seen))
                expected = truth[int(key.split("-")[1])]
                _check(row["rows"] == [[expected]] and type(row["rows"][0][0]) is int)
                values.setdefault(key, []).append(expected)
    _check(next(stream, None) is None and len(times) == 24)
    return dict(values=values, ms=_timings(times), events=len(seen))


if __name__ == "__main__":
    print(json.dumps(report(), allow_nan=False, sort_keys=True))
