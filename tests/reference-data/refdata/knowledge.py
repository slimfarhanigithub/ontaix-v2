"""The knowledge item of the reference data: renders its material as files and computes what the
product must find in it.

`render(out)` writes the two transcripts (TXT with speaker labels and WebVTT), the three documents
(Markdown) and the speaker script for speech synthesis. `expected(con, truth, manifest)` returns the
section `knowledge` of the truth file: the result of every sentence, the statements with their parts,
checks, verdicts and figures, the conflicts, duplicates and questions, and the proposals each ontology
must receive after each upload. Every figure is read from the truth file or computed with DuckDB from
the generated files.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

from refdata import config, reference_model
from refdata import knowledge_material as km

# Speaking pace of the transcript clock: seconds per word, and the silence between two turns.
SECONDS_PER_WORD = 0.42
TURN_GAP_SECONDS = 1
SESSION_START_SECONDS = 3

REQUIRED_PARTS = {
    "concept": ["name", "definition"],
    "property": ["concept", "name"],
    "relationship": ["from", "name", "to"],
    "process_step": ["step", "concept", "from", "to", "role"],
    "rule": ["applies_to", "condition", "strength"],
    "metric": ["name", "applies_to", "what_is_counted", "over_what"],
}
PART_ORDER = {
    "concept": ["name", "definition"],
    "property": ["concept", "name"],
    "relationship": ["from", "name", "to"],
    "process_step": ["step", "concept", "from", "to", "role", "trigger"],
    "rule": ["applies_to", "condition", "limit", "counted_from", "strength"],
    "metric": ["name", "applies_to", "what_is_counted", "over_what"],
}
TYPE_LABELS = {
    "concept": "Concept",
    "property": "Property",
    "relationship": "Relationship",
    "process_step": "Process step",
    "rule": "Rule",
    "metric": "Metric",
}
METRIC_MONTH = "2026-10"


def sentences() -> list[dict]:
    """Every sentence of the material, in file order, with its place in the file."""
    out: list[dict] = []
    for f in km.FILES:
        n = 0
        if f["kind"] == "transcript":
            for turn in _timed_turns(f["content"]):
                for s, start in zip(turn["sentences"], turn["sentence_starts"], strict=True):
                    n += 1
                    out.append(_row(f, n, s, {"speaker": turn["speaker"], "time": _clock(start), "turn": turn["n"]}))
        else:
            for page_no, page in enumerate(f["content"], start=1):
                for para_no, para in enumerate(page, start=1):
                    for s in para["sentences"]:
                        n += 1
                        out.append(_row(f, n, s, {"page": page_no, "paragraph": para_no}))
    return out


def sentence_index() -> dict[str, dict]:
    """Sentence by its evidence reference FILE:key."""
    return {f"{s['file_id']}:{s['key']}": s for s in sentences() if s["key"]}


def render(out: Path) -> list[Path]:
    """Writes the material as files a person uploads, and the speaker script. Returns the paths."""
    out.mkdir(parents=True, exist_ok=True)
    written = []
    speakers = {s["id"]: s for s in km.SPEAKERS}
    for f in km.FILES:
        if f["kind"] == "transcript":
            turns = _timed_turns(f["content"])
            txt = [f"{f['title']}, {f['date']}", ""]
            vtt = ["WEBVTT", ""]
            for t in turns:
                sp = speakers[t["speaker"]]
                text = " ".join(s["text"] for s in t["sentences"])
                txt.append(f"[{_clock(t['start'])}] {sp['name']} ({sp['role']}): {text}")
                vtt += [
                    str(t["n"]),
                    f"{_vtt_clock(t['start'])} --> {_vtt_clock(t['end'])}",
                    f"<v {sp['name']}>{text}",
                    "",
                ]
            written.append(_write(out / f"{f['file']}.txt", "\n".join(txt) + "\n"))
            written.append(_write(out / f"{f['file']}.vtt", "\n".join(vtt)))
        else:
            lines: list[str] = []
            for page_no, page in enumerate(f["content"], start=1):
                if page_no > 1:
                    lines += ["---", ""]
                for para in page:
                    text = " ".join(s["text"] for s in para["sentences"])
                    if para.get("heading"):
                        text = ("# " if page_no == 1 else "## ") + text
                    lines += [text, ""]
            written.append(_write(out / f"{f['file']}.md", "\n".join(lines)))
    written.append(_write(out / "speech-script.json", json.dumps(speech_script(), indent=2, ensure_ascii=False) + "\n"))
    return written


def speech_script() -> dict:
    """For each utterance of each transcript: the speaker, the text and the voice profile to synthesise it."""
    speakers = {s["id"]: s for s in km.SPEAKERS}
    files = []
    for f in km.FILES:
        if f["kind"] != "transcript":
            continue
        files.append(
            {
                "file": f["file"],
                "title": f["title"],
                "language": f["language"],
                "utterances": [
                    {
                        "n": t["n"],
                        "start": _clock(t["start"]),
                        "end": _clock(t["end"]),
                        "speaker": t["speaker"],
                        "voice": speakers[t["speaker"]]["voice"],
                        "text": " ".join(s["text"] for s in t["sentences"]),
                    }
                    for t in _timed_turns(f["content"])
                ],
            }
        )
    return {
        "note": "Input for speech synthesis; no audio is produced by the generator.",
        "speakers": km.SPEAKERS,
        "files": files,
    }


def expected(con, truth: dict, manifest: dict) -> dict:
    """The section `knowledge` of the truth file."""
    rows = sentences()
    index = {f"{s['file_id']}:{s['key']}": s for s in rows if s["key"]}
    statements = [_statement(st, index, con, truth, manifest) for st in km.STATEMENTS]
    by_sentence: dict[str, list[dict]] = {}
    for st in statements:
        for ev in st["evidence"]:
            by_sentence.setdefault(ev["sentence"], []).append(st)
    table = []
    for s in rows:
        used_by = by_sentence.get(s["id"], [])
        table.append(
            {
                "sentence": s["id"],
                "file": s["file"],
                **{k: s[k] for k in ("speaker", "time", "page", "paragraph") if k in s},
                "text": s["text"],
                "result": s["result"],
                "types": sorted({TYPE_LABELS[st["type"]] for st in used_by}),
                "statements": [st["id"] for st in used_by],
                "planted_side_talk": s.get("segment"),
            }
        )
    files = []
    for f in km.FILES:
        mine = [r for r in table if r["file"] == _file_name(f)]
        files.append(
            {
                "id": f["id"],
                "file": _file_name(f),
                "kind": f["kind"],
                "language": f["language"],
                "upload": f["batch"],
                "title": f["title"],
                "date": f.get("date"),
                "speakers": sorted({r["speaker"] for r in mine if "speaker" in r}),
                "sentences": len(mine),
                "by_result": {r: sum(1 for x in mine if x["result"] == r) for r in (km.USED, km.NO_FACT, km.OFF_TOPIC)},
                "side_talk_segments": sorted({r["planted_side_talk"] for r in mine if r["planted_side_talk"]}),
            }
        )
    questions = [
        {
            "id": f"Q{i}",
            "statement": st["id"],
            "part": part,
            "question": st["parts"][part]["question"],
        }
        for i, (st, part) in enumerate(
            ((st, p) for st in statements for p in st["parts"] if st["parts"][p].get("raises_question")), start=1
        )
    ]
    by_id = {st["id"]: st for st in statements}
    first_file = _file_name(km.FILES[0])

    def heard_first_day(st: dict) -> bool:
        return any(ev["file"] == first_file for ev in st["evidence"])

    first_day = {
        "file": first_file,
        "statements": sum(1 for st in statements if heard_first_day(st)),
        "conflicts": [c["id"] for c in km.CONFLICTS if all(heard_first_day(by_id[s]) for s in c["statements"])],
        "questions": [q["id"] for q in questions if heard_first_day(by_id[q["statement"]])],
    }
    return {
        "item": {**km.KNOWLEDGE_ITEM, "connected_by": ["Operations/Operations", "Finance/Finance"]},
        "ontology_descriptions": km.ONTOLOGY_DESCRIPTIONS,
        "speakers": [{k: v for k, v in s.items() if k != "voice"} for s in km.SPEAKERS],
        "teams_naming_supplier": sorted(
            {_speaker(by_id["ST01"], ev)["team"] for ev in by_id["ST01"]["evidence"] if ev.get("speaker")}
        ),
        "rules_of_this_file": {
            "results": [km.USED, km.NO_FACT, km.OFF_TOPIC],
            "origins": [km.SAID, km.INFERRED, km.NOT_SAID],
            "required_parts": REQUIRED_PARTS,
            "confidence": "High when the four checks pass, Medium when one fails, Low when two or more fail. "
            "Names and numbers fail when a part is Inferred; Required parts fail when a required part is Not said; "
            "Second reading is expected to pass for every planted statement.",
            "verdict": "Concept: a table holds it; property: a column; relationship: a join; process step: the "
            "order of the state log is followed (from wave 4); rule and metric: the measure can be computed. A "
            "statement with an open question has no verdict until it is answered.",
        },
        "files": files,
        "totals": {
            "sentences": len(table),
            "by_result": {r: sum(1 for x in table if x["result"] == r) for r in (km.USED, km.NO_FACT, km.OFF_TOPIC)},
            "statements": len(statements),
            "statements_by_type": {TYPE_LABELS[t]: sum(1 for st in statements if st["type"] == t) for t in TYPE_LABELS},
        },
        "sentences": table,
        "statements": statements,
        "conflicts": km.CONFLICTS,
        "duplicates": km.DUPLICATES,
        "questions": questions,
        "summary": _summary(statements),
        "proposals": _proposals(statements),
        "conformance": _conformance(statements, questions, con, truth),
        "first_day": first_day,
    }


def _file_name(f: dict) -> str:
    return f"{f['file']}.{'txt' if f['kind'] == 'transcript' else 'md'}"


def _row(f: dict, n: int, s: dict, place: dict) -> dict:
    return {
        "id": f"{f['id']}-{n:03d}",
        "file_id": f["id"],
        "file": _file_name(f),
        "language": f["language"],
        "batch": f["batch"],
        "key": s["key"],
        "text": s["text"],
        "result": s["result"],
        **({"segment": s["segment"]} if s.get("segment") else {}),
        **place,
    }


def _timed_turns(content: list) -> list[dict]:
    t = SESSION_START_SECONDS
    turns = []
    for item in content:
        if isinstance(item, int):
            t += item
            continue
        speaker, sents = item
        starts = []
        cursor = t
        for s in sents:
            starts.append(cursor)
            cursor += max(1, math.ceil(len(s["text"].split()) * SECONDS_PER_WORD))
        turns.append(
            {
                "n": len(turns) + 1,
                "speaker": speaker,
                "sentences": sents,
                "sentence_starts": starts,
                "start": t,
                "end": cursor,
            }
        )
        t = cursor + TURN_GAP_SECONDS
    return turns


def _clock(seconds: int) -> str:
    return f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"


def _vtt_clock(seconds: int) -> str:
    return _clock(seconds) + ".000"


def _write(path: Path, text: str) -> Path:
    path.write_bytes(text.encode("utf-8"))
    return path


def _speaker(st: dict, ev: dict) -> dict:
    return next(s for s in km.SPEAKERS if s["id"] == ev["speaker"])


def _statement(st: dict, index: dict, con, truth: dict, manifest: dict) -> dict:
    evidence = []
    for ref in st["evidence"]:
        s = index[ref]
        evidence.append(
            {
                "sentence": s["id"],
                "file": s["file"],
                **{k: s[k] for k in ("speaker", "time", "page", "paragraph") if k in s},
                "excerpt": s["text"],
                "language": s["language"],
            }
        )
    parts = {}
    for name in PART_ORDER[st["type"]]:
        p = dict(st["parts"][name])
        required = name in REQUIRED_PARTS[st["type"]] or p.get("required", False)
        if p["origin"] == km.NOT_SAID:
            required = p.get("required", False)
        p["required"] = required
        p["raises_question"] = p["origin"] == km.NOT_SAID and required
        if p.get("source", "").count(":"):
            p["source"] = index[p["source"]]["id"]
        if not p.get("question"):
            p.pop("question", None)
        parts[name] = p
    inferred_any = any(p["origin"] == km.INFERRED for p in parts.values())
    missing = any(p["raises_question"] for p in parts.values())
    checks = {
        "quote_in_material": "Passed",
        "names_and_numbers_in_quotes": "Failed" if inferred_any else "Passed",
        "second_reading": "Passed",
        "required_parts": "Failed" if missing else "Passed",
    }
    failed = sum(1 for v in checks.values() if v == "Failed")
    conflict = next((c["id"] for c in km.CONFLICTS if st["id"] in c["statements"]), None)
    duplicate = next((d for d in km.DUPLICATES if d["statement"] == st["id"]), None)
    batches = sorted({index[ref]["batch"] for ref in st["evidence"]})
    out = {
        "id": st["id"],
        "type": st["type"],
        "type_label": TYPE_LABELS[st["type"]],
        "wording": st["wording"],
        "parts": parts,
        "evidence": evidence,
        "files": sorted({e["file"] for e in evidence}),
        "first_upload": batches[0],
        "uploads": batches,
        "status": "With a question" if missing else "Ready",
        "checks": checks,
        "confidence": ["High", "Medium"][failed] if failed < 2 else "Low",
        "conflict": conflict,
        "same_as": duplicate["same_as"] if duplicate else None,
        "verdict": _verdict(st["check"], con, truth, manifest),
    }
    for k in ("process", "trigger_between_processes"):
        if k in st:
            out[k] = st[k]
    if st["type"] == "process_step":
        out["verdict"]["from_wave"] = "W4"
    return out


def _verdict(check: dict, con, truth: dict, manifest: dict) -> dict:
    kind = check["kind"]
    rm = truth["reference_model"]
    if kind == "concept":
        c = next((c for c in rm["concepts"] if c["concept"] == check["concept"]), None)
        if c is None:
            gap = next(g for g in rm["gap_concepts"] if g["concept"] == check["concept"])
            return {"verdict": "No data", "why": gap["why"]}
        return {"verdict": "Confirmed", "figure": {"table": f"{c['source']}.{c['table']}", "records": c["rows"]}}
    if kind == "property":
        c = next(c for c in rm["concepts"] if c["concept"] == check["concept"])
        p = next(p for p in c["properties"] if p["property"] == check["property"])
        return {
            "verdict": "Confirmed",
            "figure": {
                "column": f"{c['source']}.{c['table']}.{p['column']}",
                "filled": p["filled"],
                "fill_rate": p["fill_rate"],
            },
        }
    if kind == "no_column":
        hits = [
            f"{e['source']}.{e['table']}.{c['name']}"
            for e in manifest["tables"]
            for c in e["columns"]
            if any(w in c["name"].lower() for w in check["words"])
        ]
        if hits:
            raise ValueError(f"a column holds what the statement says has no data: {hits}")
        return {"verdict": "No data", "why": check["why"], "columns_searched_for": check["words"]}
    if kind in ("relationship", "relationship_contradicted"):
        r = next(r for r in rm["relationships"] if r["relationship"] == check["relationship"])
        figure = {"join": f"{r['column']} = {r['refers_to']}", "rows": r["rows"], "unmatched": r["unmatched"]}
        if kind == "relationship":
            return {"verdict": "Confirmed", "figure": figure}
        return {
            "verdict": "Contradicted",
            "records": r["unmatched"],
            "figure": figure,
            "why": "rows of the many side whose related record does not exist",
        }
    if kind == "rule":
        rule = next(x for x in truth["rules"] if x["id"] == check["rule"])
        return {"verdict": "Confirmed", "figure": {"rule": rule["id"], "name": rule["name"], **rule["as_of"]}}
    if kind == "metric":
        m = next(x for x in truth["metrics"] if x["id"] == check["metric"])
        v = next(v for v in m["values"] if v["month"] == METRIC_MONTH and v["plant"] is None)
        return {
            "verdict": "Confirmed",
            "figure": {
                "metric": m["id"],
                "name": m["name"],
                "month": METRIC_MONTH,
                "value": v["value"],
                "unit": m["unit"],
            },
        }
    if kind == "transition":
        n = _transitions(con, check["from"], check["to"])
        return {
            "verdict": "Confirmed",
            "figure": {
                "from": config.PO_STATE_NAMES[check["from"]],
                "to": config.PO_STATE_NAMES[check["to"]],
                "transitions_as_of": n,
            },
        }
    if kind == "skipped_state":
        n = _transitions(con, check["from"], check["to"])
        return {
            "verdict": "Contradicted",
            "records": n,
            "why": f"orders that went from {config.PO_STATE_NAMES[check['from']]} to "
            f"{config.PO_STATE_NAMES[check['to']]} without the state {config.PO_STATE_NAMES[check['skipped']]}",
            "figure": {
                "from": config.PO_STATE_NAMES[check["from"]],
                "to": config.PO_STATE_NAMES[check["to"]],
                "transitions_as_of": n,
                "rule_sent_without_approval_matches": next(x for x in truth["rules"] if x["id"] == "R06")["as_of"][
                    "matches"
                ],
            },
        }
    if kind == "query":
        return {"verdict": "Confirmed", "figure": _open_order(check["query"], con, truth)}
    if kind == "no_data":
        return {"verdict": "No data", "why": check["why"]}
    if kind == "open_question":
        ref = check.get("rule") or check.get("metric")
        return {"verdict": None, "why": "waits for the answer to its question", "reference": ref}
    raise ValueError(kind)


def _transitions(con, old: str, new: str) -> int:
    return con.execute(
        f"""SELECT count(*) FROM purchasing.po_status_hist
            WHERE old_st = '{old}' AND new_st = '{new}' AND chg_ts <= TIMESTAMP '{config.CUTOFF.isoformat(sep=" ")}'"""
    ).fetchone()[0]


def _open_order(which: str, con, truth: dict) -> dict:
    states = {s["value"]: s["records"] for s in truth["states"]["purchase_order"]["states"]}
    if which == "open_order_operations":
        open_states = ["CR", "AP", "SE", "CF"]
        return {
            "table": "erp.purchasing.po_header",
            "records": sum(states[s] for s in open_states),
            "states": [config.PO_STATE_NAMES[s] for s in open_states],
        }
    n = con.execute(
        """SELECT count(*) FROM purchasing.po_header o WHERE o.status IN ('RC', 'CL') AND NOT EXISTS
           (SELECT 1 FROM dbo.invoice i WHERE i.purchase_order_number = CAST(o.po_id AS VARCHAR))"""
    ).fetchone()[0]
    return {
        "table": "erp.purchasing.po_header, fin.dbo.invoice",
        "records": n,
        "states": [config.PO_STATE_NAMES[s] for s in ("RC", "CL")],
        "condition": "no invoice names the order",
    }


def _home(concept: str) -> tuple[str, str]:
    for c in reference_model.CONCEPTS + reference_model.GAP_CONCEPTS:
        if c["concept"] == concept:
            return c["ontology"], c["domain_product"]
    raise KeyError(concept)


def _proposals(statements: list[dict]) -> dict:
    src = {s["id"]: s for s in km.STATEMENTS}
    in_conflict = {sid for c in km.CONFLICTS for sid in c["statements"]}
    found: dict[str, list[dict]] = {"Operations": [], "Finance": []}

    def add(onto: str, proposal: dict, st: dict) -> None:
        existing = next(
            (p for p in found[onto] if {k: v for k, v in p.items() if k not in ("statements", "upload")} == proposal),
            None,
        )
        if existing:
            existing["statements"].append(st["id"])
            existing["upload"] = min(existing["upload"], st["first_upload"])
            return
        found[onto].append({**proposal, "statements": [st["id"]], "upload": st["first_upload"]})

    for st in statements:
        if st["type"] not in ("concept", "property", "relationship") or st["id"] in in_conflict:
            continue
        check = src[st["id"]]["check"]
        if st["same_as"]:
            onto, _ = _home(st["same_as"])
            add(onto, {"kind": "same as", "name": st["parts"]["name"]["value"], "same_as": st["same_as"]}, st)
        elif st["type"] == "concept":
            onto, dp = _home(check["concept"])
            add(onto, {"kind": "concept", "name": check["concept"], "domain_product": dp}, st)
            for r in reference_model.REUSE:
                if r["concept"] == check["concept"]:
                    add(r["reused_by"], {"kind": "reuse", "name": check["concept"], "home": r["home"]}, st)
        elif st["type"] == "property":
            concept = st["parts"]["concept"]["value"]
            onto, _ = _home(concept)
            add(onto, {"kind": "property", "concept": concept, "name": st["parts"]["name"]["value"]}, st)
        else:
            name = f"{st['parts']['from']['value']} {st['parts']['name']['value']} {st['parts']['to']['value']}"
            onto = next(r[1] for r in reference_model.RELATIONSHIPS if r[0] == check["relationship"])
            add(onto, {"kind": "relationship", "name": name}, st)
    for c in km.CONFLICTS:
        first = min(st["first_upload"] for st in statements if st["id"] in c["statements"])
        for onto in c["ontologies"]:
            found[onto].append(
                {
                    "kind": "conflict",
                    "name": c["label"],
                    "conflict": c["id"],
                    "statements": c["statements"],
                    "upload": first,
                }
            )
    by_id = {st["id"]: st for st in statements}
    result = {}
    for onto, props in found.items():
        repeated = [p for p in props if p["upload"] == 1 and any(2 in by_id[s]["uploads"] for s in p["statements"])]
        result[onto] = {
            "after_upload_1": [p for p in props if p["upload"] == 1],
            "added_by_upload_2": [p for p in props if p["upload"] == 2],
            "not_proposed_again_by_upload_2": repeated,
            "counts": {
                k: sum(1 for p in props if p["kind"] == k)
                for k in ("concept", "property", "relationship", "reuse", "same as", "conflict")
            },
        }
    result["not_proposed"] = {
        "types": ["Process step", "Rule", "Metric"],
        "why": "a rule or a metric heard in knowledge is attached as evidence when a builder writes it; process steps "
        "are prepared for a process",
        "statements_merged_by_upload_2": [
            st["id"]
            for st in statements
            if st["uploads"] == [1, 2] and st["type"] in ("rule", "metric", "process_step")
        ],
    }
    return result


def _summary(statements: list[dict]) -> dict:
    ontology = [s for s in statements if s["type"] in ("concept", "property", "relationship")]
    process = [s for s in statements if s["type"] == "process_step"]
    logic = [s for s in statements if s["type"] in ("rule", "metric")]
    return {
        "Ontology": {"statements": len(ontology)},
        "Process": {
            "statements": len(process),
            "steps": [
                {
                    "process": s["process"],
                    "statement": s["id"],
                    **{p: s["parts"][p]["value"] for p in ("step", "concept", "from", "to", "role", "trigger")},
                }
                for s in process
            ],
        },
        "Business logic": {
            "statements": len(logic),
            "rules": [s["id"] for s in logic if s["type"] == "rule"],
            "metrics": [s["id"] for s in logic if s["type"] == "metric"],
        },
    }


def _conformance(statements: list[dict], questions: list[dict], con, truth: dict) -> dict:
    gaps = []
    for qd in km.QUESTIONS_FROM_DATA:
        if qd["kind"] == "a state value nobody named":
            s = next(s for s in truth["states"]["inbound_delivery"]["states"] if s["value"] == qd["state"])
            gaps.append({**qd, "state": s["state"], "value": s["value"], "records": s["records"]})
        elif qd["kind"] == "a transition that is not designed":
            n = _transitions(con, qd["from"], qd["to"])
            gaps.append(
                {**qd, "from": config.PO_STATE_NAMES[qd["from"]], "to": config.PO_STATE_NAMES[qd["to"]], "records": n}
            )
        else:
            defs = truth["query_history"]["definitions"]
            gaps.append(
                {
                    **qd,
                    "name": "Late delivery",
                    "definitions": [
                        {
                            "name": d["name"],
                            "calls": d["calls"],
                            "rows_returned_each_call": d["rows_returned_each_call"],
                        }
                        for d in defs
                    ],
                    "records": defs[0]["rows_returned_each_call"],
                    "other_records": defs[1]["rows_returned_each_call"],
                }
            )
    return {
        "contradicted": [
            {"statement": s["id"], "wording": s["wording"], "records": s["verdict"]["records"]}
            for s in statements
            if s["verdict"]["verdict"] == "Contradicted"
        ],
        "conflicts": [c["id"] for c in km.CONFLICTS],
        "open_questions": [q["id"] for q in questions],
        "questions_from_data": gaps,
        "verdicts": {
            label: sum(1 for s in statements if s["verdict"]["verdict"] == v)
            for label, v in (
                ("Confirmed", "Confirmed"),
                ("Contradicted", "Contradicted"),
                ("No data", "No data"),
                ("Waits for its question", None),
            )
        },
        "first_month_step_28": {
            "statement": next(s["id"] for s in statements if s["wording"] == "An order is approved before it is sent."),
            "question_from_data": "QD2",
        },
    }


_SPLIT = re.compile(r"(?<=[.?!])\s+(?=[A-ZÀ-ÖØ-Þ])")


def split_sentences(text: str) -> list[str]:
    """How a reader splits the text of one turn or paragraph into sentences."""
    return [s for s in _SPLIT.split(text.strip()) if s]
