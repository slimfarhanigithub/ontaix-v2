"""Exercise the same typed draft and vetoes on all supported handlers."""

import pytest

from trial.candidate_adapter import assess
from trial.suggestion_catalog import compact


@pytest.mark.parametrize("arm", ["native", "langchain", "llamaindex"])
@pytest.mark.parametrize("ending", ["", ";", ";;"])
def test_scoped_wildcard_on_fixed_proposal(arm, ending):
    sql = (
        """WITH src AS (SELECT balance_cents AS n FROM memory.ops.rental_sessions),
    scoped AS (SELECT t.* FROM src AS t) SELECT SUM(n) FROM scoped"""
        + ending
    )
    text = compact(dict(answerable=True, sql=sql, missing=[])) if arm == "native" else sql
    peer = None if arm == "native" else dict(sql=sql.rstrip(";"))
    job = dict(arm=arm, domain=40, question="Total the signed amounts", skip=None)
    payload = dict(choices=[dict(message=dict(role="assistant", content=text), finish_reason="stop")])
    verdict = assess(job, payload, peer, derived=True)
    if ending == ";;":
        assert verdict.kind in {"invalid", "blocked"} and not verdict.sql
    else:
        assert verdict.kind == "sql" and verdict.sql == sql.rstrip(";").replace(
            "SUM(n)", "SUM(CAST(n AS DECIMAL(38,0)))"
        )
