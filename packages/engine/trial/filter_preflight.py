"""Exercise the optional compiler through the installed handlers with fixed messages."""

from __future__ import annotations

import json
from functools import partial
from pathlib import Path
from unittest.mock import patch

from ontaix_engine.analytics.filtered_windows import compile_window_filters, draft_filtered_report
from ontaix_engine.models.draft import DraftedQuery
from trial import candidate_preflight as scenarios
from trial import integer_requests as study
from trial.concise_requests import own
from trial.entity_preflight import PREVIOUS, _requests, probe
from trial.filter_study import controls
from trial.holdout_policy import screen
from trial.holdout_requests import Scoped, binding, opportunities
from trial.meter_reader import Replay
from trial.postgres_load import _check, _sha
from trial.projected_study import controls as percentage_controls
from trial.suggestion_catalog import compact
from trial.transfer_study import attempts

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/filtered-windows"


def examples(job: dict):
    d = job["domain"]
    r = study.release(d)
    eid, entity, day, _, qty, _, note, _, flag = r.fields
    frame = f"OVER (PARTITION BY {entity} ORDER BY {day}, {eid} ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)"
    for fn, arg in (("MIN", qty), ("MAX", qty), ("AVG", qty), ("SUM", qty), ("COUNT", note), ("COUNT", "*")):
        stmt = (
            f"SELECT COALESCE(SUM(t.v),0) FROM (SELECT {fn}({arg}) "
            f"FILTER (WHERE {flag}) {frame} AS v FROM {r.table}) AS t"
        )
        compiled = compile_window_filters(stmt, study.binding(d))
        _check(compiled != stmt and frame in compiled)
        raw = scenarios._text(job["arm"], dict(answerable=True, sql=stmt, missing=[]))
        yield scenarios.Probe(fn + ("-all" if arg == "*" else ""), job, raw, "sql", compiled)


def preserved() -> dict:
    jobs = {j["id"]: j for j in opportunities() if j["arm"] == "native" and not j["repeat"]}

    class Plans(Scoped):
        def __init__(self, d):
            super().__init__(d)
            self.items = []

        def plan(self, sql):
            self.items.append(sql)

    count = 0
    changes = []
    for a in attempts():
        if not a.proposed:
            continue
        job = jobs[a.key[:5]]
        model = Replay(own(job, entity_ranks=True), dict(answerable=True, sql=a.proposed, missing=[]))
        source = Plans(a.domain)
        result = draft_filtered_report(job["question"], binding(a.domain), model, source)
        if not isinstance(result, DraftedQuery):
            raise ValueError("Missing compiled draft")
        _check(
            model.used
            and result.attempts == 1
            and not result.executed_by_engine
            and source.items == [result.sql]
        )
        _check(screen(result.sql, a.domain) is None)
        if a.revised != result.sql:
            changes.append(a.key)
            if a.key == "34-00-langchain-first":
                _check(result.sql == controls(34)[a.arm][0])
            else:
                _check(result.sql == percentage_controls()[a.key][0])
        count += 1
    _check(count == 137 and len(changes) == 4)
    return dict(accepted=count, changed=changes)


def preflight() -> dict:
    # Select only the new option in the old transport harness. Keep
    # every parser, scripted message, metadata source and test unchanged.
    with patch.object(scenarios, "assess", partial(scenarios.assess, filtered=True)):
        result = probe()
        baseline = json.loads(
            (PREVIOUS.parent / "entity-ranking" / "preflight.json").read_text(encoding="utf-8")
        )
        _check(result == baseline)
        jobs = study.schedule()
        first, _ = _requests(jobs)
        added = [p for j in jobs if j["id"].endswith("-03") and not j["repeat"] for p in examples(j)]
        common = {}
        trace = []
        for p, response in zip(added, scenarios._replies(added, first, entity_ranks=True), strict=True):
            _check(scenarios._outcome(p, response) == "sql")
            arm = p.job["arm"]
            group = common.setdefault((p.job["domain"], p.name), {})
            _check(arm not in group)
            group[arm] = response.sql
            trace.append((p.job["id"], arm, p.name, response.digest, _sha(response.sql or "")))
        _check(len(added) == 54 and len(common) == 18)
        _check(all(set(t) == set(study.ARMS) and len(set(t.values())) == 1 for t in common.values()))
    return dict(
        baseline=result,
        added=len(added),
        matched=len(common),
        digest=_sha(compact(trace)),
        earlier=preserved(),
    )


if __name__ == "__main__":
    report = preflight()
    _check(report == json.loads((ROOT / "preflight.json").read_text(encoding="utf-8")))
    print(json.dumps(report, sort_keys=True, allow_nan=False))
