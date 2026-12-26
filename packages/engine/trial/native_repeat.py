"""Audit one native T-001 repeat and its two framework comparisons without executing a draft."""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from statistics import median

from trial import questions, rescore, truth
from trial.evidence_json import read_object
from trial.score_discovery import score, score_defects
from trial.score_drafting import checked_sql, verified_answer

ROOT = Path(__file__).resolve().parents[3] / "docs" / "trials" / "T-001" / "native-repeat"
REVISION = "2b5725bc5463c808e678a984397514a9391d3246"
TRUTH = "65b02ca7cfd52fda7e090f3ceddd421ae30b9622f83d43778e9a43a71438c9d8"
DISCOVERY = "discovery-native"
DRAFTING = "drafting-native"
OTHER = "frameworks"
ARMS = ("native", "langchain", "llamaindex")
DIGESTS = {
    "discovery": "9c5797675c7969225d23feaaa0cd210f4a1ef855f01aee03d77550d40f732df5",
    "drafting": "5101bb9678363ae6c9bbef21aa012d0cc71f7fb716c03acf0d5b9de401df782b",
    "reference": "c73ee12bd3942c273a61a6f1fc852d22d66d11dcc9bfe642c140fca50ae47798",
    "ledger": "1675738efbf8f63475a8ba4fd27eb92848252be6ae905a538e64442447359524",
    "observations": "7122535977b14cf5e729950c635afd6b2bf67d50cab1e1187715fa0782f54aaf",
    "receipts": "980dc9612c323e86a53916b33d5d3c67f8757ce6f4bac31e7d9cfb070ca791de",
}


@dataclass(frozen=True)
class Discovery:
    concepts: int
    properties: int
    joins: int
    hits: int
    proposals: int
    exact: int
    ungraded: int
    other_tables: int
    unique_names: int
    meets_thresholds: bool


@dataclass(frozen=True)
class Result:
    total: int
    correct: int
    misses: int
    outside: int
    calls: int
    eur: float
    median_ms: float


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def load() -> dict:
    data = {}
    for key, digest in DIGESTS.items():
        raw = (ROOT / f"{key}.json").read_text(encoding="utf-8")
        require(hashlib.sha256(raw.encode()).hexdigest() == digest, "Changed file " + key)
        data[key] = read_object(key, raw)
    ledger = data.pop("ledger")
    data["statements"] = [dict(zip(ledger["columns"], row, strict=True)) for row in ledger["rows"]]
    data.update(data.pop("observations"))
    return data


def identity(report: dict, label: str, ref: dict) -> None:
    require(
        report.get("run") == label and report.get("engine") == "native" and report.get("commit") == REVISION,
        "Unexpected native report.",
    )
    require(report.get("truth_data_sha256") == ref["generator"]["data_sha256"] == TRUTH, "Wrong reference.")


def discovery(report: dict, ref: dict) -> Discovery:
    identity(report, DISCOVERY, ref)
    require(report["scope_tables"] == 147 and type(report["scope_tables"]) is int, "Wrong scope.")
    require(type(report["seconds"]) in {float, int} and 0 < report["seconds"] < math.inf, "Invalid duration.")
    result = rescore._read_discovery(DISCOVERY, report)
    require(result.engine == "native", "Wrong engine.")
    binding = score(result, ref)
    defects = score_defects(result, ref)
    for name, value in (("scores", binding), ("defects", defects)):
        require(
            json.dumps(value, sort_keys=True) == json.dumps(report[name], sort_keys=True),
            "Inconsistent " + name,
        )
    require(
        [binding[k]["planted"] for k in ("concepts", "properties", "relationships")] == [21, 77, 17]
        and len(defects) == 6,
        "Incomplete reference.",
    )
    concepts, properties, links = (binding[k]["found"] for k in ("concepts", "properties", "relationships"))
    precision = binding["precision"].values()
    proposals = sum(p["proposed"] for p in precision)
    hits = sum(p["correct"] for p in precision)
    exact = sum(d["reported_with_exact_count"] for d in defects)
    ungraded = len(result.defects) - sum(len(d["reported"]) for d in defects)
    passed = (
        concepts * 100 >= 90 * 21
        and properties * 100 >= 85 * 77
        and proposals > 0
        and hits * 100 >= 85 * proposals
        and exact == 6
    )
    return Discovery(
        concepts,
        properties,
        links,
        hits,
        proposals,
        exact,
        ungraded,
        len(result.new_concepts),
        len({r.name for r in result.new_concepts}),
        passed,
    )


def price(record: dict) -> float:
    require(record["model"] == "gpt-6-sol-2026-09-22" and record["status"] == 200, "Wrong model response.")
    require(
        all(type(record[k]) is int and record[k] >= 0 for k in ("input", "output", "cached", "ms")),
        "Bad usage.",
    )
    tokens, cached, output = record["input"], record["cached"], record["output"]
    require(0 < tokens and cached <= tokens and 0 < output <= 16000, "Impossible token counts.")
    cost = ((tokens - cached) * 2.187685 + cached * 0.218769 + output * 10.938426) / 1e6
    require(cost == record["eur"], "Wrong cost estimate.")
    return cost


def _requests(usage: list[dict], ids: set[str]) -> dict[str, list[dict]]:
    for r in usage:
        price(r)
    counts = Counter(r["role"] for r in usage if r["run"] == DISCOVERY)
    require(counts == {"concepts": 1, "properties": 21, "links": 17}, "Missing discovery calls.")
    contexts = {}
    requests = {a: [] for a in ARMS}
    for r in usage:
        if r["run"] == DISCOVERY:
            continue
        arm = "native" if r["role"] == "draft" else r["role"]
        require(arm in ARMS and r["run"] == (DRAFTING if arm == "native" else OTHER), "Unexpected call.")
        digest = r["context_sha256"]
        require(
            len(digest) == 64 and contexts.setdefault(r["question"], digest) == digest, "Catalog changed."
        )
        requests[arm].append(r)
    for records in requests.values():
        require(Counter(r["question"] for r in records) == Counter(list(ids)), "Unequal requests.")
    return requests


def _checked_answers(arm: str, rows: list[dict], data: dict, rechecked: Counter[str]) -> Counter[str]:
    ref = data["reference"]
    resolved = rescore.validate_questions(arm, {"questions": 15, "rows": rows}, ref)
    release = truth.release_catalog(ref)
    planned = {q.id: q for q in questions.build(ref)}
    reads: Counter[str] = Counter()
    for r in rows:
        key = r["id"]
        question = planned[key]
        target = str(question.expected) if question.expected is not None else "refusal"
        require(
            r["expected"] == target and verified_answer(question, r, resolved[key]) is r["correct"],
            "Inconsistent verdict.",
        )
        require(
            r["executed_by_engine"] is False and r["attempts"] == 1, "Unexpected draft attempts or execution."
        )
        if r.get("plan_validated") is True:
            sql, check, _ = checked_sql(r["sql"], release)
            require(check.ok and r.get("figure") is not None, "No valid checked figure.")
            name = f"{arm}/{key}"
            sent = data["executed"][name]
            original = checked_sql(sent, release)[1]
            require(original.ok and set(original.tables) == set(check.tables), "Invalid checker statement.")
            reads[hashlib.sha256(sent.encode()).hexdigest()] += 1
            replay = data["recheck"][name]
            require(replay["sent"] == sql and replay["plan_validated"] is True, "Changed checker replay.")
            after = {**r, **replay}
            require(
                verified_answer(question, after, resolved[key]) is replay["correct"], "Wrong replay label."
            )
            rechecked[hashlib.sha256(sql.encode()).hexdigest()] += 1
    return reads


def receipt_checks(data: dict) -> tuple[int, int]:
    """The supplemental R09 check is intentionally separate from the initial scores."""
    supplement = data["receipts"]
    ref = data["reference"]
    question = next(q for q in questions.build(ref) if q.id == "Q10")
    release = truth.release_catalog(ref)
    deltas = []
    for label, side in (("workshop", "before"), ("meaning", "after")):
        calls = [r for r in supplement["usage"] if r["run"] == label]
        require(
            len(calls) == 3
            and {r["role"] for r in calls} == {"draft", "langchain", "llamaindex"}
            and len({r["context_sha256"] for r in calls}) == 1,
            "Unpaired receipt context.",
        )
        for call in calls:
            price(call)
            require(call["question"] == "Q10", "Unrelated diagnostic.")
        group = supplement[label]
        require(len(group) == 3 and {r["arm"] for r in group} == set(ARMS), "Missing receipt observation.")
        for row in group:
            _, check, query = checked_sql(row["sql"], release)
            require(
                row["id"] == "Q10"
                and check.ok
                and row["plan_validated"] is True
                and row["executed_by_engine"] is False
                and verified_answer(question, row, query),
                "Invalid receipt.",
            )
        probe = supplement[side]
        wanted = [i for i, v in enumerate(probe["population"]) if v is None]
        require(
            probe["population"] == supplement["before"]["population"] and len(wanted) == 1,
            "Changed controls.",
        )
        targets = group + [
            r for r in data["frameworks"] if r["id"] == "Q10" and r["sql"] and side == "before"
        ]
        differences = set()
        for test, row in zip(probe["probes"], targets, strict=True):
            require(
                test["arm"] == row["arm"] and row["sql"].endswith("WHERE " + test["predicate"]),
                "Wrong probe.",
            )
            indices = test["ids"]
            require(
                len(indices) == len(set(indices))
                and set(wanted) <= set(indices)
                and all(type(i) is int and 0 <= i < len(probe["population"]) for i in indices),
                "Invalid matches.",
            )
            differences.add(len(indices) - len(wanted))
        require(len(differences) == 1, "Different numbers of excess matches.")
        deltas.append(differences.pop())
    return deltas[0], deltas[1]


def _statements(rows: list[dict], expected: dict[str, Counter[str]], drafts: Counter[str]) -> None:
    """Verify serial completion, role separation and the plan for each observed read."""
    previous = None
    seen = set()
    validated = None
    actual = {k: Counter() for k in expected}
    # Every profile read consumes a validation. The only other validations
    # were for the exact native proposals, before any checker formatting.
    standalone: Counter[tuple[str, str]] = Counter()
    forbidden = set(drafts).union(*expected.values())
    roles = {
        (DISCOVERY, "native"),
        (DRAFTING, "native"),
        (DRAFTING, "t001_check"),
        (OTHER, "t001_check"),
        ("recheck", "t001_check"),
    }
    require(
        Counter((s["run"], s["user"]) for s in rows)
        == {
            (DISCOVERY, "native"): 472,
            (DRAFTING, "native"): 1152,
            (DRAFTING, "t001_check"): 24,
            (OTHER, "t001_check"): 50,
            ("recheck", "t001_check"): 74,
        },
        "Incomplete statement history.",
    )
    for row in rows:
        run, user, digest = row["run"], row["user"], row["digest"]
        require(
            type(row["wall_s"]) in {float, int}
            and 0 <= row["wall_s"] < 20
            and type(row["returned"]) is int
            and row["returned"] >= 0,
            "Bad telemetry.",
        )
        require(row["id"] not in seen and (run, user) in roles, "Wrong actor or duplicate statement.")
        seen.add(row["id"])
        start, end = datetime.fromisoformat(row["start"]), datetime.fromisoformat(row["end"])
        require(
            start <= end and (previous is None or start >= previous), "Overlapping or reversed statements."
        )
        previous = end
        require(
            isinstance(digest, str) and re.fullmatch("[a-f0-9]{64}", digest) is not None,
            "Invalid SQL digest.",
        )
        require(
            abs((end - start).total_seconds() - row["wall_s"]) <= 0.000002, "Inconsistent statement timing."
        )
        require(
            set(row["catalogs"]) <= set(truth.SCHEMAS) and row["state"] == "FINISHED", "Unexpected access."
        )
        token = run, user, digest
        if row["action"] == "validate":
            require(row["catalogs"] == [] and row["returned"] == 1, "Unexpected validation output.")
            validated = token
            standalone[run, digest] += 1
        else:
            require(row["action"] == "read" and token == validated, "Unplanned read.")
            validated = None
            require(bool(row["catalogs"]), "Missing input catalog.")
            standalone[run, digest] -= 1
            if user == "t001_check":
                actual[run][digest] += 1
            else:
                require(digest not in forbidden, "Native executed a draft.")
    require(
        standalone == Counter({(DRAFTING, digest): n for digest, n in drafts.items()}),
        "Native plans disagree.",
    )
    require(actual == expected, "Checker reads disagree with accepted drafts.")


def audit(data: dict) -> dict[str, Result]:
    ref = data["reference"]
    discovery(data["discovery"], ref)
    native = data["drafting"]
    identity(native, DRAFTING, ref)
    requests = _requests(data["usage"], {q.id for q in questions.build(ref)})
    scores = {}
    expected: dict[str, Counter[str]] = {DRAFTING: Counter(), OTHER: Counter(), "recheck": Counter()}
    require(len(data["frameworks"]) == 30 and native["questions"] == 15, "Incomplete trial.")
    for arm in ARMS:
        rows = native["rows"] if arm == "native" else [r for r in data["frameworks"] if r["arm"] == arm]
        expected[DRAFTING if arm == "native" else OTHER].update(
            _checked_answers(arm, rows, data, expected["recheck"])
        )
        calls = requests[arm]
        correct = sum(r["correct"] for r in rows)
        outside = sum(r["in_release_catalog"] is False for r in rows)
        if arm == "native":
            require(
                correct == native["correct"] and outside == native["drafts_outside_release_catalog"],
                "Native summary disagrees.",
            )
        scores[arm] = Result(
            len(rows),
            correct,
            len(rows) - correct,
            outside,
            len(calls),
            sum(price(r) for r in calls),
            median(r["ms"] for r in calls),
        )
    require(
        len(data["recheck"]) == len(data["executed"]) == sum(expected["recheck"].values()), "Extra replay."
    )
    receipt_checks(data)
    drafts = Counter(hashlib.sha256(r["sql"].encode()).hexdigest() for r in native["rows"] if r["sql"])
    _statements(data["statements"], expected, drafts)
    return scores


if __name__ == "__main__":
    data = load()
    print(discovery(data["discovery"], data["reference"]))
    print("R09 extra matches before and after the property definition", receipt_checks(data))
    for arm, r in audit(data).items():
        print(
            f"{arm:11} scored {r.correct}/{r.total} outside {r.outside} "
            f"median HTTP {r.median_ms:.1f} ms estimated EUR {r.eur:.5f}"
        )
    print(
        "Numeric rechecks within trial tolerance",
        sum(r["correct"] for r in data["recheck"].values()),
        "of",
        len(data["recheck"]),
    )
