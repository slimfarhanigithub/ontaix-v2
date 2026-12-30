"""Evaluate the frozen typed selection path with synthetic data and one offline model."""

from __future__ import annotations

import json
from collections import Counter
from contextlib import closing
from decimal import Decimal
from pathlib import Path
from statistics import median
from xml.etree import ElementTree as ET

from ontaix_engine.analytics.business_query import Access, Filter, Selection
from ontaix_engine.analytics.query_targets import XMLA
from ontaix_engine.analytics.selection_schema import selection_schema
from ontaix_engine.provider_json import decode_response
from trial.integer_policy import envelope
from trial.local_cpu import local_model
from trial.local_generation import validate
from trial.postgres_load import _check, _sha
from trial.query_target_study import PLANNER, SCOPES, SEEDS, _mapping, population, reference, render
from trial.suggestion_catalog import compact

QUESTIONS = "3e0c924d13b1b97d48deef205dd415aaaac38b9e88f56cfe10d19dde5c6138b6"
SCOPE = SCOPES[1]


def keyset(path: Path, pin: str = QUESTIONS):
    data = path.read_text(encoding="utf-8")
    _check(_sha(data) == pin)
    cases = json.loads(data)
    _check(len({r["question"] for r in cases}) == len(cases) == 12)
    _check(sum(r["selection"] is None for r in cases) == 3)
    for case in cases:
        key = case["selection"]
        selected = Selection.model_validate_json(compact(key)) if key is not None else None
        if selected is not None:
            pair(selected)
        yield case["question"], selected


def pair(s: Selection):
    return render(s, SCOPE)


def match(a: Selection, b: Selection):
    def canonical(selection):
        values = sorted((f.key, sorted(f.members)) for f in selection.filters)
        return selection.model_dump(exclude={"filters"}), values

    return canonical(a) == canonical(b)


def request(question: str, model) -> dict:
    b = _mapping("trino")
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

    class Capture:
        count = 0
        reply = None

        def complete_json(self, system, user):
            self.count += 1
            _check(self.count == 1)
            self.reply = model.complete_json(system, user)
            return self.reply

    path = Capture()
    try:
        selected = PLANNER.draft(question, b, a, path)
    except ValueError:
        _check(path.count == 1)
        return dict(kind="abstain" if path.reply == {} else "invalid", selection=None)
    _check(path.count == 1)
    return dict(kind="proposal", selection=selected.model_dump())


def evaluate(expected: Selection | None, row: dict) -> str:
    if row["kind"] == "abstain":
        return "correct_gap" if expected is None else "false_refusal"
    if row["kind"] != "proposal":
        return row["kind"]
    if expected is None:
        return "false_acceptance"
    actual = Selection.model_validate_json(compact(row["selection"]))
    return "matched" if match(actual, expected) else "wrong_selection"


class Incomplete(RuntimeError):
    pass


class Local:
    def __init__(self, generate, *, constrained: bool = False):
        self.constrained = constrained
        self.generate = generate
        self.record: dict = {}

    def complete_json(self, system, user):
        messages = [dict(role="system", content=system), dict(role="user", content=user)]
        self.record["request"] = _sha(compact(messages))
        from time import perf_counter_ns

        start = perf_counter_ns()
        try:
            if self.constrained:
                schema = selection_schema(json.loads(user)["catalog"])
                self.record["schema"] = _sha(compact(schema))
                reply, ns = self.generate(messages, response_schema=schema)
            else:
                reply, ns = self.generate(messages)
            self.record.update(elapsed_ns=ns)
            validate(reply)
            raw, _ = envelope(reply)
        except Exception as exc:
            self.record.setdefault("elapsed_ns", perf_counter_ns() - start)
            raise RuntimeError("Invalid local capture") from exc
        self.record.update(
            elapsed_ns=ns,
            tokens=[reply["usage"][key] for key in ("prompt_tokens", "completion_tokens")],
            finish=reply["choices"][0]["finish_reason"],
            digest=_sha(raw) if raw is not None else None,
        )
        if raw is None:
            raise Incomplete("Incomplete response")
        return decode_response(raw)


def generate(home: Path, questions: Path, output: Path, *, pin: str = QUESTIONS, constrained: bool = False):
    prompts = [q for q, _ in keyset(questions, pin)]
    with output.open("x", encoding="utf-8", newline="\n") as out, local_model(home) as ask:
        for i, q in enumerate(prompts):
            model = Local(ask, constrained=constrained)
            try:
                row = request(q, model)
            except Incomplete:
                row = dict(kind="incomplete", selection=None)
            except Exception as exc:
                row = dict(kind="error", error=type(exc).__name__, selection=None)
            out.write(compact(dict(index=i, question=_sha(q), **model.record, **row)) + "\n")
            out.flush()
            print(i + 1, flush=True)


def check_record(question: str, row: dict):
    class Template:
        def complete_json(self, system, user):
            self.schema = _sha(compact(selection_schema(json.loads(user)["catalog"])))
            self.digest = _sha(
                compact([dict(role="system", content=system), dict(role="user", content=user)])
            )
            return {}

    template = Template()
    request(question, template)
    if "schema" in row:
        _check(row["schema"] == template.schema)
    _check(row["request"] == template.digest and type(row["elapsed_ns"]) is int and row["elapsed_ns"] > 0)
    _check(row["kind"] in {"proposal", "abstain", "invalid", "error", "incomplete"})
    _check((row["kind"] == "proposal") == bool(row["selection"]))
    if row["kind"] == "error":
        _check(bool(row["error"]))
        return
    if row["kind"] != "incomplete":
        _check(row["finish"] == "stop" and isinstance(row["digest"], str) and len(row["digest"]) == 64)
    else:
        _check(row["digest"] is None)
    a, b = row["tokens"]
    _check(0 < a <= 8192 - 512 and 0 <= b <= 512)


def score(
    questions: Path, captures: Path, duckdb, *, pin: str = QUESTIONS, constrained: bool = False
) -> dict:
    jobs = list(keyset(questions, pin))
    records = list(map(json.loads, captures.read_text(encoding="utf-8").splitlines()))
    checks = []
    for i, ((question, want), row) in enumerate(zip(jobs, records, strict=True)):
        _check(row["index"] == i and row["question"] == _sha(question))
        check_record(question, row)
        _check(("schema" in row) == constrained)
        status = evaluate(want, row)
        test = dict(index=i, status=status, wrong=[], reads=0)
        if row["kind"] == "proposal":
            proposed = Selection.model_validate_json(compact(row["selection"]))
            sql, dax = pair(proposed)
            element = ET.fromstring(XMLA.execute_element(dax))
            _check(element.findtext(".//{*}Statement") == dax.statement)
            _check([p.text for p in element.findall(".//{*}Value")] == list(dax.arguments))
            _check(
                tuple(map(str, sql.arguments)) == dax.arguments and sql.selection_hash == dax.selection_hash
            )
            test.update(sql=sql.statement_hash, dax=dax.statement_hash)
        checks.append(test)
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
            for (_, want), capture, case in zip(jobs, records, checks, strict=True):
                if want is None or "sql" not in case:
                    continue
                got = Selection.model_validate_json(compact(capture["selection"]))
                sql, _ = pair(got)
                actual = []
                for result in conn.execute(sql.statement, sql.arguments).fetchall():
                    n = result[-1]
                    _check(n is None or type(n) in (int, Decimal) and int(n) == n)
                    actual.append((*map(str, result[:-1]), None if n is None else int(n)))
                if got.top is None:
                    actual.sort()
                expected = reference(want, SCOPE, rows)
                case["reads"] += 1
                if actual != expected:
                    case["wrong"].append(seed)
    for case in checks:
        if case["status"] == "matched":
            _check(case["reads"] == len(SEEDS))
            case["status"] = "wrong_value" if case["wrong"] else "correct"
    times = sorted(r["elapsed_ns"] / 1e6 for r in records if "elapsed_ns" in r)
    return dict(
        questions=len(checks),
        outcomes=dict(Counter(c["status"] for c in checks)),
        correct=sum(c["status"] in {"correct", "correct_gap"} for c in checks),
        tokens=[sum(r["tokens"][i] for r in records if "tokens" in r) for i in range(2)],
        terminations=dict(Counter(r.get("finish", "error") for r in records)),
        median_ms=median(times) if times else None,
        max_ms=max(times) if times else None,
        structural_dax=sum("dax" in c for c in checks),
        live_dax=0,
        reads=sum(c["reads"] for c in checks),
        mismatches=sum(len(c["wrong"]) for c in checks),
        cases=checks,
    )
