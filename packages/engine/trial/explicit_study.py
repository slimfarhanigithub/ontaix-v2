"""Audit a controlled language contract separately from the free-form generation trials."""

from __future__ import annotations

import json
from contextlib import closing
from decimal import Decimal
from importlib import import_module
from pathlib import Path
from xml.etree import ElementTree as ET

from ontaix_engine.analytics.business_query import Access, Filter, Selection
from ontaix_engine.analytics.explicit_query import Wording
from ontaix_engine.analytics.query_targets import XMLA
from trial.holdout_requests import verified
from trial.postgres_load import _check, _sha
from trial.query_target_study import PLANNER, SCOPES, SEEDS, _mapping, population, reference
from trial.suggestion_catalog import compact
from trial.typed_local import match

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/explicit-query-checks"
PIN = "55d084bdc71aa3ccf329600b9e04389056a34072b411807d69acab56194b872c"
OLD = ROOT.parent / "typed-schema"
PREVIOUS = "0eed64f706871d3a2b7096b37c3d16d2498faca8824f9c02f03ec3306f155a80"
SCOPE = SCOPES[1]


def inputs(target):
    b = _mapping(target)
    a = Access(
        tenant=b.tenant,
        source=b.source,
        principal="viewer",
        revision=b.revision,
        target=b.target,
        connection=b.connection,
        scope_mode="independent",
        allowed_metrics=("net", "units"),
        allowed_dimensions=("region", "shop", "day"),
        scope=(Filter(key="region", members=SCOPE),),
        read_only=True,
        delegated=True,
    )
    names = Wording(
        tenant=b.tenant,
        source=b.source,
        revision=b.revision,
        metrics=(("net", "total net sales in cents"), ("units", "count of nonblank unit entries")),
        dimensions=(("shop", "shop"), ("region", "region"), ("day", "day")),
        members=(("shop", ("A", "B", "C")), ("region", ("EAST", "WEST"))),
    )
    return b, a, names


def resolve_one(question, proposal=None):
    results = []
    for target in ("trino", "xmla"):
        b, a, names = inputs(target)
        try:
            if proposal is None:
                s = PLANNER.explicit(question, b, a, names)
            else:
                s = PLANNER.explicit(question, b, a, names, proposal=proposal)
        except ValueError:
            results.append(None)
            continue
        p = PLANNER.compile(s, b, a)
        if target == "xmla":
            element = ET.fromstring(XMLA.execute_element(p))
            _check(element.findtext(".//{*}Statement") == p.statement)
            _check([x.text for x in element.findall(".//{*}Value")] == list(p.arguments))
        results.append((s, p))
    sql, dax = results
    if not sql or not dax:
        _check(sql is dax is None)
        return None
    _check(sql[0] == dax[0] and tuple(map(str, sql[1].arguments)) == dax[1].arguments)
    return sql


def examples():
    cases = json.loads(verified("questions.json", PIN, folder=ROOT))
    _check(len(cases) == len({r["question"] for r in cases}) == 28)
    for r in cases:
        key = r["selection"]
        yield r["question"], Selection.model_validate_json(compact(key)) if key is not None else None


def audit():
    result = dict(total=0, matched=0, correct_refusals=0, wrong=0, false_admissions=0, false_refusals=0)
    for q, want in examples():
        result["total"] += 1
        sql = resolve_one(q)
        if want is None:
            label = "false_admissions" if sql else "correct_refusals"
        elif not sql:
            label = "false_refusals"
        else:
            label = "matched" if match(sql[0], want) else "wrong"
        result[label] += 1
    return result


def registered():
    prior = json.loads(verified("results.json", PREVIOUS, folder=OLD))
    reviewed = vetoed = requests = supported = 0
    for name, pins in prior.items():
        questions = json.loads(verified(name + ".json", pins["questions_sha256"], folder=OLD))
        rows = verified(name + ".jsonl", pins["captures_sha256"], folder=OLD)
        for q, r in zip(questions, map(json.loads, rows.splitlines()), strict=True):
            requests += 1
            _check(_sha(q["question"]) == r["question"])
            if q["selection"] is not None:
                key = Selection.model_validate_json(compact(q["selection"]))
                supported += int(resolve_one(q["question"], key) is not None)
            if r["kind"] == "proposal":
                reviewed += 1
                proposal = Selection.model_validate_json(compact(r["selection"]))
                vetoed += int(resolve_one(q["question"], proposal) is None)
    return dict(reviewed=reviewed, vetoed=vetoed, requests=requests, expressible_references=supported)


def evaluate(duckdb):
    pairs = [(want, resolve_one(q)) for q, want in examples() if want is not None]
    output = []
    with closing(
        duckdb.connect(":memory:", config={"threads": 1, "enable_external_access": "false"})
    ) as conn:
        conn.execute("CREATE SCHEMA ops")
        conn.execute(
            "CREATE TABLE ops.sales(area VARCHAR,outlet VARCHAR,sold DATE,amount BIGINT,units BIGINT)"
        )
        for seed in SEEDS:
            rows = population(seed)
            conn.execute("DELETE FROM ops.sales")
            if rows:
                conn.executemany("INSERT INTO ops.sales VALUES (?,?,?,?,?)", rows)
            for i, (want, sql) in enumerate(pairs):
                if not sql:
                    continue
                got, query = sql
                results = []
                for row in conn.execute(query.statement, query.arguments).fetchall():
                    v = row[-1]
                    _check(v is None or type(v) in (int, Decimal) and int(v) == v)
                    results.append((*map(str, row[:-1]), None if v is None else int(v)))
                if got.top is None:
                    results.sort()
                expected = reference(want, SCOPE, rows)
                output.append((seed, i, query.context_hash, expected, results))
    return dict(
        cases=audit(),
        prior=registered(),
        duckdb=duckdb.__version__,
        reads=len(output),
        mismatches=sum(expected != actual for *_, expected, actual in output),
        digest=_sha(compact(output)),
        live_dax=0,
    )


if __name__ == "__main__":
    result = evaluate(import_module("duckdb"))
    _check(result == json.loads((ROOT / "results.json").read_text(encoding="utf-8")))
    print(result)
