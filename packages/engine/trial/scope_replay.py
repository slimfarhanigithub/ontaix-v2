"""What the scoped native path would veto on two completed studies. No new drafts or reads."""

from __future__ import annotations

import json
from collections import Counter

from ontaix_engine.analytics.scoped_draft import direct_checks, draft_scalar, location_gap
from ontaix_engine.models.draft import DraftedQuery
from trial import effort_requests, effort_score, shape_requests, shape_score
from trial.postgres_load import _check


class _Reply:
    def __init__(self, response):
        self.body = response
        self.count = 0

    def complete_json(self, system, user):
        self.count += 1
        _check(self.count == 1)
        return self.body


class _Offline:
    def __init__(self, catalog):
        self.catalog = catalog
        self.plans = []

    def tables(self, refs):
        _check(set(refs) == {t.ref for t in self.catalog.tables})
        return list(self.catalog.tables)

    def plan(self, sql):
        self.plans.append(sql)
        return None

    def profile(self, table):
        raise AssertionError("Unexpected profiling")

    def join_profile(self, from_table, from_column, to_table, to_column):
        raise AssertionError("Unexpected join profiling")


def report() -> dict:
    result: dict[str, dict] = {}
    for study, scorer in ((shape_requests, shape_score), (effort_requests, effort_score)):
        _, scores, _ = scorer.replay(peers=False)
        for row in scores:
            if row["arm"] != "native":
                continue
            group = result.setdefault(
                row.get("effort", "previous"),
                dict(
                    counts=Counter(),
                    before=[],
                    literal_or_table=[],
                    lost=[],
                    false_accepted=[],
                    unavailable=[],
                ),
            )
            d = row["domain"]
            release = study.linked() if d == study.DOMAINS[1] else study.release(d)
            key = row["id"]
            counts = group["counts"]
            counts["questions"] += 1
            if location_gap(row["question"], release):
                group["before"].append(key)
            reply = row["metrics"]["reply"].get("proposal")
            if reply is None:
                group["unavailable"].append(key)
                continue
            counts["retained"] += 1
            sql = reply.get("sql")
            if sql and not direct_checks(sql, release):
                group["literal_or_table"].append(key)
            source = _Offline(study.catalog(d))
            model = _Reply(reply)
            decision = draft_scalar(row["question"], release, model, source)
            _check(model.count == decision.attempts and len(source.plans) <= 1)
            if row["verdict"] == "false_acceptance":
                group["false_accepted"].append(key)
                counts["stopped_before_model"] += model.count == 0
            if row["verdict"] == "correct":
                counts["previously_correct"] += 1
            if row["observed"]:
                counts["previously_executed"] += 1
                if not isinstance(decision, DraftedQuery) or source.plans != [sql.strip().rstrip(";")]:
                    group["lost"].append(key)
    return result


if __name__ == "__main__":
    print(json.dumps(report(), allow_nan=False, sort_keys=True))
