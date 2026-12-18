"""US-140: the knowledge item of the reference data — the scripted workshop, the second transcript and the
three documents — and what the truth file says the product must find in them (US-013, US-014, US-016,
US-017, US-204, US-207, US-208).

These tests check the material and the expectations against each other and against the figures of the
generated data. They read the files as a person uploads them, never the module that wrote them, wherever
the files can speak.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

import pytest

from refdata import config, knowledge
from refdata import truth as truth_module

MATERIAL = Path(__file__).resolve().parents[1] / "knowledge"
RESULTS = {"Used", "No fact", "Off topic"}
TYPE_LABELS = {
    "concept": "Concept",
    "property": "Property",
    "relationship": "Relationship",
    "process_step": "Process step",
    "rule": "Rule",
    "metric": "Metric",
}
TXT_LINE = re.compile(r"^\[(\d{2}):(\d{2}):(\d{2})\] (\w+) \(([^)]+)\): (.+)$")


@pytest.fixture(scope="session")
def k(truth) -> dict:
    return truth["knowledge"]


@pytest.fixture(scope="session")
def con(generated, manifest):
    c = truth_module.connect(generated, manifest)
    yield c
    c.close()


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFC", text.lower().replace("’", "'"))
    return " " + " ".join(re.findall(r"[\w']+", text)) + " "


def _parse_txt(path: Path) -> list[dict]:
    turns = []
    for line in path.read_text("utf-8").splitlines()[2:]:
        m = TXT_LINE.match(line)
        assert m, f"{path.name}: a line without time and speaker label: {line!r}"
        h, mi, s, name, role, text = m.groups()
        turns.append({"seconds": int(h) * 3600 + int(mi) * 60 + int(s), "name": name, "role": role, "text": text})
    return turns


def _parse_md(path: Path) -> list[dict]:
    paragraphs, page, para = [], 1, 0
    for block in path.read_text("utf-8").split("\n\n"):
        block = block.strip()
        if not block:
            continue
        if block == "---":
            page, para = page + 1, 0
            continue
        para += 1
        paragraphs.append({"page": page, "paragraph": para, "text": block.lstrip("#").strip()})
    return paragraphs


def _sentences_from_files(k: dict) -> list[dict]:
    """The sentences as a reader of the uploaded files finds them, with speaker and time, or page and paragraph."""
    speakers = {s["name"]: s for s in k["speakers"]}
    out = []
    for f in k["files"]:
        path = MATERIAL / f["file"]
        if f["kind"] == "transcript":
            for turn in _parse_txt(path):
                for text in knowledge.split_sentences(turn["text"]):
                    out.append({"file": f["file"], "speaker": speakers[turn["name"]]["id"], "text": text})
        else:
            for p in _parse_md(path):
                for text in knowledge.split_sentences(p["text"]):
                    out.append({"file": f["file"], "page": p["page"], "paragraph": p["paragraph"], "text": text})
    return out


# The material as files


def test_us140_checked_in_material_is_what_the_generator_renders(tmp_path, generated):
    rendered = {p.name: p.read_bytes() for p in knowledge.render(tmp_path / "k")}
    in_out = {p.name: p.read_bytes() for p in (generated / "knowledge").iterdir()}
    checked_in = {p.name: p.read_bytes() for p in MATERIAL.iterdir()}
    assert rendered == checked_in == in_out


def test_us140_transcripts_parse_with_time_and_one_of_six_speakers(k):
    names = {s["name"]: s for s in k["speakers"]}
    assert len(names) == 6
    for f in (f for f in k["files"] if f["kind"] == "transcript"):
        turns = _parse_txt(MATERIAL / f["file"])
        assert turns, f["file"]
        times = [t["seconds"] for t in turns]
        assert times == sorted(times) and len(set(times)) == len(times)
        for t in turns:
            assert t["name"] in names and t["role"] == names[t["name"]]["role"]
        vtt = (MATERIAL / f["file"].replace(".txt", ".vtt")).read_text("utf-8")
        assert vtt.startswith("WEBVTT\n")
        assert vtt.count(" --> ") == len(turns)


def test_us207_every_sentence_read_from_the_files_is_in_the_table_in_order(k):
    table = k["sentences"]
    read = _sentences_from_files(k)
    assert [(r["file"], r["text"]) for r in read] == [(s["file"], s["text"]) for s in table]
    for r, s in zip(read, table, strict=True):
        for place in ("speaker", "page", "paragraph"):
            if place in r:
                assert s[place] == r[place], s["sentence"]


def test_us140_workshop_has_six_speakers_and_two_teams(k):
    w1 = next(f for f in k["files"] if f["id"] == "W1")
    assert len(w1["speakers"]) == 6
    teams = {s["team"] for s in k["speakers"] if s["team"] != "Data team"}
    assert teams == {"Operations", "Finance"}


def test_us140_speech_script_matches_the_transcripts_and_voices_are_distinct():
    script = json.loads((MATERIAL / "speech-script.json").read_text("utf-8"))
    voices = [(s["voice"]["gender"], s["voice"]["age_band"], s["voice"]["accent"]) for s in script["speakers"]]
    assert len(voices) == 6 and len(set(voices)) == 6
    assert len({v[2] for v in voices}) == 6
    ids = {s["id"]: s for s in script["speakers"]}
    for f in script["files"]:
        turns = _parse_txt(MATERIAL / f"{f['file']}.txt")
        assert [u["text"] for u in f["utterances"]] == [t["text"] for t in turns]
        for u, t in zip(f["utterances"], turns, strict=True):
            assert u["speaker"] in ids and ids[u["speaker"]]["name"] == t["name"]
            assert u["voice"] == ids[u["speaker"]]["voice"]


def test_us140_material_names_no_company():
    legal_forms = r"\b(gmbh|ltd|inc|plc|llc|s\.a\.|sarl|sas|ag|bv|s\.r\.o|sp\. z o\.o)\b"
    for path in MATERIAL.iterdir():
        assert not re.search(legal_forms, path.read_text("utf-8").lower()), path.name


# Every sentence has one result, and the counts add up


def test_us207_every_sentence_has_exactly_one_result(k):
    ids = [s["sentence"] for s in k["sentences"]]
    assert len(ids) == len(set(ids))
    for s in k["sentences"]:
        assert s["result"] in RESULTS, s["sentence"]


def test_us207_counts_add_up_per_file_and_in_total(k):
    for f in k["files"]:
        mine = [s for s in k["sentences"] if s["file"] == f["file"]]
        assert f["sentences"] == len(mine) == sum(f["by_result"].values())
        for r in RESULTS:
            assert f["by_result"][r] == sum(1 for s in mine if s["result"] == r)
    assert k["totals"]["sentences"] == len(k["sentences"]) == sum(f["sentences"] for f in k["files"])
    assert k["totals"]["by_result"] == {
        r: sum(f["by_result"][r] for f in k["files"]) for r in ("Used", "No fact", "Off topic")
    }
    assert k["totals"]["statements"] == len(k["statements"]) == sum(k["totals"]["statements_by_type"].values())


def test_us207_a_sentence_is_used_exactly_when_a_statement_cites_it(k):
    cited: dict[str, set] = {}
    for st in k["statements"]:
        for ev in st["evidence"]:
            cited.setdefault(ev["sentence"], set()).add(st["id"])
    for s in k["sentences"]:
        assert (s["result"] == "Used") == (s["sentence"] in cited), s["sentence"]
        assert set(s["statements"]) == cited.get(s["sentence"], set())
        expected_types = {TYPE_LABELS[st["type"]] for st in k["statements"] if st["id"] in s["statements"]}
        assert set(s["types"]) == expected_types


def test_us207_every_evidence_is_a_used_sentence_and_never_off_topic(k):
    by_id = {s["sentence"]: s for s in k["sentences"]}
    for st in k["statements"]:
        assert st["evidence"], f"{st['id']} has no quote"
        for ev in st["evidence"]:
            s = by_id[ev["sentence"]]
            assert s["result"] == "Used"
            assert s["result"] != "Off topic" and s["planted_side_talk"] is None
            assert ev["excerpt"] == s["text"] and ev["file"] == s["file"]


def test_us207_side_talk_is_planted_where_the_plan_says(k):
    off = [s for s in k["sentences"] if s["result"] == "Off topic"]
    assert all(s["planted_side_talk"] for s in off)
    assert all(s["planted_side_talk"] is None for s in k["sentences"] if s["result"] != "Off topic")
    w1 = {s["planted_side_talk"] for s in off if s["file"].endswith("workshop-1.txt")}
    assert w1 == {"start", "end", "break", "off_topic_1", "off_topic_2"}
    w2 = {s["planted_side_talk"] for s in off if s["file"].endswith("workshop-2.txt")}
    assert w2 == {"start", "end"}
    docs = [s for s in k["sentences"] if s["file"].endswith(".md")]
    assert all(s["result"] != "Off topic" for s in docs)
    # The two exchanges off the topic each hold sentences of more than one speaker.
    for segment in ("off_topic_1", "off_topic_2"):
        assert len({s["speaker"] for s in off if s["planted_side_talk"] == segment}) >= 2


def test_us207_side_talk_comes_first_and_last_and_the_break_is_a_pause(k):
    w1 = [s for s in k["sentences"] if s["file"].endswith("workshop-1.txt")]
    assert w1[0]["planted_side_talk"] == "start" and w1[-1]["planted_side_talk"] == "end"
    seconds = [int(s["time"][:2]) * 3600 + int(s["time"][3:5]) * 60 + int(s["time"][6:]) for s in w1]
    gaps = [b - a for a, b in zip(seconds, seconds[1:], strict=False)]
    biggest = gaps.index(max(gaps))
    assert max(gaps) >= 600
    assert w1[biggest]["planted_side_talk"] == "break" and w1[biggest + 1]["planted_side_talk"] == "break"


# Statements: parts, origins, checks and questions


def test_us208_each_statement_shows_the_parts_of_its_type(k):
    for st in k["statements"]:
        assert list(st["parts"]) == knowledge.PART_ORDER[st["type"]], st["id"]
    assert {st["type"] for st in k["statements"]} == set(TYPE_LABELS)


def test_us208_a_said_part_is_in_its_quotes(k):
    for st in k["statements"]:
        quotes = _norm(" ".join(ev["excerpt"] for ev in st["evidence"]))
        for name, p in st["parts"].items():
            if p["origin"] == "Said":
                assert _norm(p["said_as"]) in quotes, f"{st['id']}.{name}: {p['said_as']!r}"


def test_us208_an_inferred_part_names_where_it_comes_from(k):
    ids = {s["sentence"]: s for s in k["sentences"]}
    for st in k["statements"]:
        for p in st["parts"].values():
            if p["origin"] != "Inferred":
                continue
            assert p["source"] == "speaker" or p["source"] in ids
            if p["source"] != "speaker":
                assert ids[p["source"]]["result"] == "Used"
                assert ids[p["source"]]["file"] in st["files"] or ids[p["source"]]["file"] in {
                    ev["file"] for ev in st["evidence"]
                }


def test_us208_three_parts_nobody_says_each_raise_a_question_and_stay_empty(k):
    raised = [(st["id"], n) for st in k["statements"] for n, p in st["parts"].items() if p["raises_question"]]
    assert len(raised) == 3 == len(k["questions"])
    assert [(q["statement"], q["part"]) for q in k["questions"]] == raised
    for st in k["statements"]:
        for name, p in st["parts"].items():
            if p["origin"] == "Not said":
                assert p["value"] is None
            if name in knowledge.REQUIRED_PARTS[st["type"]] and p["origin"] == "Not said":
                assert p["raises_question"], f"{st['id']}.{name} is required, not said and asks nothing"
        assert (st["status"] == "With a question") == any(p["raises_question"] for p in st["parts"].values())
    first_day = next(q for q in k["questions"] if q["part"] == "counted_from")
    assert "two working days" in next(st for st in k["statements"] if st["id"] == first_day["statement"])["wording"]


def test_us208_confidence_follows_the_four_checks(k):
    for st in k["statements"]:
        failed = sum(1 for v in st["checks"].values() if v == "Failed")
        assert st["confidence"] == ("High" if failed == 0 else "Medium" if failed == 1 else "Low"), st["id"]
        inferred = any(p["origin"] == "Inferred" for p in st["parts"].values())
        assert (st["checks"]["names_and_numbers_in_quotes"] == "Failed") == inferred
        assert (st["checks"]["required_parts"] == "Failed") == (st["status"] == "With a question")


def test_us013_statements_from_the_french_document_are_in_english_with_french_excerpts(k):
    french = [st for st in k["statements"] if any(ev["language"] == "fr" for ev in st["evidence"])]
    assert len(french) >= 4
    french_words = {"une", "chaque", "est", "réception", "ligne", "quantité", "les", "du", "de"}
    for st in french:
        assert not french_words & set(_norm(st["wording"]).split()), st["wording"]
        for ev in st["evidence"]:
            if ev["language"] == "fr":
                assert french_words & set(_norm(ev["excerpt"]).split())
    only_french = [st for st in french if all(ev["language"] == "fr" for ev in st["evidence"])]
    assert len(only_french) >= 2


def test_us013_supplier_is_named_by_both_teams_and_merged(k):
    supplier = next(
        st for st in k["statements"] if st["type"] == "concept" and st["parts"]["name"]["value"] == "Supplier"
    )
    teams = {s["id"]: s["team"] for s in k["speakers"]}
    assert {teams[ev["speaker"]] for ev in supplier["evidence"] if "speaker" in ev} == {"Operations", "Finance"}
    assert k["teams_naming_supplier"] == ["Finance", "Operations"]


# Conflicts and duplicates


def test_us014_three_conflicts_one_of_each_kind(k):
    kinds = [c["kind"] for c in k["conflicts"]]
    assert sorted(kinds) == sorted(
        ["one label with two definitions", "one definition under two labels", "two relationships that cannot both hold"]
    )
    by_id = {st["id"]: st for st in k["statements"]}
    for c in k["conflicts"]:
        a, b = (by_id[s] for s in c["statements"])
        assert a["conflict"] == b["conflict"] == c["id"]
        sources = {(ev["file"], ev.get("speaker")) for st in (a, b) for ev in st["evidence"]}
        assert len(sources) == 2, c["id"]
        if c["kind"] == "one label with two definitions":
            assert a["parts"]["name"]["value"] == b["parts"]["name"]["value"] == "Open order"
            assert a["parts"]["definition"]["value"] != b["parts"]["definition"]["value"]
        if c["kind"] == "one definition under two labels":
            assert a["parts"]["name"]["value"] != b["parts"]["name"]["value"]
            assert a["parts"]["definition"]["value"] == b["parts"]["definition"]["value"]
        if c["kind"] == "two relationships that cannot both hold":
            assert a["type"] == b["type"] == "relationship"


def test_us140_the_first_transcript_alone_holds_the_conflict_and_the_question_of_the_first_day(k):
    first = k["first_day"]
    assert first["file"] == next(f["file"] for f in k["files"] if f["id"] == "W1")
    assert len(first["conflicts"]) == 1 and len(first["questions"]) == 1
    conflict = next(c for c in k["conflicts"] if c["id"] == first["conflicts"][0])
    assert conflict["label"] == "Open order"
    question = next(q for q in k["questions"] if q["id"] == first["questions"][0])
    assert question["part"] == "counted_from"


def test_us014_four_duplicates_are_offered_as_same_as(k):
    by_id = {st["id"]: st for st in k["statements"]}
    assert len(k["duplicates"]) == 4
    same_as = [
        p for o in ("Operations", "Finance") for p in k["proposals"][o]["after_upload_1"] if p["kind"] == "same as"
    ]
    assert len(same_as) == 4
    for d in k["duplicates"]:
        dup, original = by_id[d["statement"]], by_id[d["of_statement"]]
        assert original["parts"]["name"]["value"] == d["same_as"] == dup["same_as"]
        assert any(p["name"] == dup["parts"]["name"]["value"] and p["same_as"] == d["same_as"] for p in same_as)
        for o in ("Operations", "Finance"):
            concepts = [p["name"] for p in k["proposals"][o]["after_upload_1"] if p["kind"] == "concept"]
            assert dup["parts"]["name"]["value"] not in concepts


def test_us017_each_ontology_receives_its_own_proposals_and_supplier_has_one_home(k):
    ops, fin = k["proposals"]["Operations"], k["proposals"]["Finance"]
    all_ops = ops["after_upload_1"] + ops["added_by_upload_2"]
    all_fin = fin["after_upload_1"] + fin["added_by_upload_2"]
    ops_concepts = {p["name"] for p in all_ops if p["kind"] == "concept"}
    fin_concepts = {p["name"] for p in all_fin if p["kind"] == "concept"}
    assert not ops_concepts & fin_concepts
    assert "Supplier" in ops_concepts and "Supplier" not in fin_concepts
    assert {p["name"] for p in all_fin if p["kind"] == "reuse"} == {"Supplier", "Purchase order"}
    assert {"Invoice", "Payment"} <= fin_concepts
    assert any(p["kind"] == "conflict" and p["conflict"] == "C1" for p in all_fin)


def test_us016_the_second_transcript_adds_proposals_and_repeats_none(k):
    for onto in ("Operations", "Finance"):
        p = k["proposals"][onto]
        first = [{x: v for x, v in q.items() if x not in ("statements", "upload")} for q in p["after_upload_1"]]
        for q in p["added_by_upload_2"]:
            assert {x: v for x, v in q.items() if x not in ("statements", "upload")} not in first
            assert q["upload"] == 2
        assert p["added_by_upload_2"], onto
        assert all(q in p["after_upload_1"] for q in p["not_proposed_again_by_upload_2"])
    repeated_ops = k["proposals"]["Operations"]["not_proposed_again_by_upload_2"]
    assert any(q["kind"] == "concept" and q["name"] == "Supplier" for q in repeated_ops)
    by_id = {st["id"]: st for st in k["statements"]}
    w2_statements = {st["id"] for st in k["statements"] if 2 in st["uploads"]}
    accounted = set()
    for onto in ("Operations", "Finance"):
        for q in k["proposals"][onto]["added_by_upload_2"] + k["proposals"][onto]["not_proposed_again_by_upload_2"]:
            accounted |= set(q["statements"])
    for sid in w2_statements - accounted:
        assert by_id[sid]["type"] in ("rule", "metric", "process_step")


def test_us209_summary_counts_add_up_to_the_statements(k):
    s = k["summary"]
    assert s["Ontology"]["statements"] + s["Process"]["statements"] + s["Business logic"]["statements"] == len(
        k["statements"]
    )
    processes = {step["process"] for step in s["Process"]["steps"]}
    assert processes == {"Purchase to delivery", "Invoice to payment"}


def test_us140_two_triggers_between_the_processes_and_one_role_in_both(k, truth):
    planted = truth["processes"]["invoice_to_payment"]
    triggers = [st["trigger_between_processes"] for st in k["statements"] if st.get("trigger_between_processes")]
    assert sorted(triggers) == sorted(planted["triggers_between_processes"])
    steps = k["summary"]["Process"]["steps"]
    roles = {
        p: {s["role"].lower() for s in steps if s["process"] == p}
        for p in ("Purchase to delivery", "Invoice to payment")
    }
    assert planted["role_in_both"].lower() in roles["Purchase to delivery"] & roles["Invoice to payment"]


# The verdict of the data, and every figure against the truth file and the files


def test_us204_every_verdict_figure_equals_the_truth_file(k, truth):
    rm = truth["reference_model"]
    concepts = {c["concept"]: c for c in rm["concepts"]}
    rels = {r["relationship"]: r for r in rm["relationships"]}
    rules = {r["id"]: r for r in truth["rules"]}
    metrics = {m["id"]: m for m in truth["metrics"]}
    gaps = {g["concept"] for g in rm["gap_concepts"]}
    for st in k["statements"]:
        v = st["verdict"]
        fig = v.get("figure", {})
        if "table" in fig and st["type"] == "concept" and "states" not in fig:
            c = next(c for c in concepts.values() if f"{c['source']}.{c['table']}" == fig["table"])
            assert fig["records"] == c["rows"]
        if "column" in fig:
            src, table_col = fig["column"].split(".", 1)
            c = next(c for c in concepts.values() if c["source"] == src and table_col.startswith(c["table"] + "."))
            p = next(p for p in c["properties"] if p["column"] == table_col[len(c["table"]) + 1 :])
            assert (fig["filled"], fig["fill_rate"]) == (p["filled"], p["fill_rate"])
        if "join" in fig:
            r = next(r for r in rels.values() if f"{r['column']} = {r['refers_to']}" == fig["join"])
            assert (fig["rows"], fig["unmatched"]) == (r["rows"], r["unmatched"])
        if "rule" in fig:
            assert {x: fig[x] for x in ("evaluated", "matches", "no_match", "not_evaluated")} == rules[fig["rule"]][
                "as_of"
            ]
        if "metric" in fig:
            value = next(
                x for x in metrics[fig["metric"]]["values"] if x["month"] == fig["month"] and x["plant"] is None
            )
            assert fig["value"] == value["value"]
        if st["type"] == "concept" and v["verdict"] == "No data":
            assert st["parts"]["name"]["value"] in gaps
    assert {
        st["parts"]["name"]["value"]
        for st in k["statements"]
        if st["type"] == "concept" and st["verdict"]["verdict"] == "No data"
    } == gaps


def test_us204_contradicted_statements_carry_the_records_of_the_data(k, truth, con):
    contradicted = {
        st["wording"]: st["verdict"] for st in k["statements"] if st["verdict"]["verdict"] == "Contradicted"
    }
    sent = contradicted["An order is approved before it is sent."]
    skipped = con.execute(
        "SELECT count(*) FROM purchasing.po_status_hist WHERE old_st = 'CR' AND new_st = 'SE'"
    ).fetchone()[0]
    assert sent["records"] == skipped == next(r for r in truth["rules"] if r["id"] == "R06")["as_of"]["matches"]
    lines = next(v for w, v in contradicted.items() if "invoice line" in w)
    assert lines["records"] == truth["defects"]["orphan_invoice_lines"]["orphan_lines"]
    assert len(contradicted) == 2
    assert k["conformance"]["contradicted"] == [
        {"statement": st["id"], "wording": st["wording"], "records": st["verdict"]["records"]}
        for st in k["statements"]
        if st["verdict"]["verdict"] == "Contradicted"
    ]


def test_us204_process_steps_count_the_transitions_of_the_state_log(k, con):
    names = {v: key for key, v in config.PO_STATE_NAMES.items()}
    for st in k["statements"]:
        fig = st["verdict"].get("figure", {})
        if st["type"] == "process_step" and st["verdict"]["verdict"] == "Confirmed":
            n = con.execute(
                f"SELECT count(*) FROM purchasing.po_status_hist WHERE old_st = '{names[fig['from']]}' "
                f"AND new_st = '{names[fig['to']]}'"
            ).fetchone()[0]
            assert fig["transitions_as_of"] == n
            assert (fig["from"], fig["to"]) == (st["parts"]["from"]["value"], st["parts"]["to"]["value"])
        if st["type"] == "process_step":
            assert st["verdict"]["from_wave"] == "W4"


def test_us204_both_meanings_of_open_order_have_their_figure(k, truth, con):
    c1 = next(c for c in k["conflicts"] if c["id"] == "C1")
    by_id = {st["id"]: st for st in k["statements"]}
    ops, fin = (by_id[s]["verdict"]["figure"] for s in c1["statements"])
    states = {s["state"]: s["records"] for s in truth["states"]["purchase_order"]["states"]}
    assert ops["records"] == sum(states[s] for s in ("Created", "Approved", "Sent", "Confirmed"))
    n = con.execute(
        """SELECT count(*) FROM purchasing.po_header o WHERE o.status IN ('RC', 'CL') AND o.po_id NOT IN
           (SELECT TRY_CAST(purchase_order_number AS BIGINT) FROM dbo.invoice
            WHERE TRY_CAST(purchase_order_number AS BIGINT) IS NOT NULL)"""
    ).fetchone()[0]
    assert fin["records"] == n


def test_us204_a_statement_with_a_question_has_no_verdict_yet(k):
    for st in k["statements"]:
        if st["status"] == "With a question":
            assert st["verdict"]["verdict"] is None
        else:
            assert st["verdict"]["verdict"] in ("Confirmed", "Contradicted", "No data")
    counts = k["conformance"]["verdicts"]
    assert sum(counts.values()) == len(k["statements"])


def test_us205_the_facts_nobody_said_are_questions_from_the_data_with_their_figure(k, truth, con):
    qd = {q["kind"]: q for q in k["conformance"]["questions_from_data"]}
    shipped = qd["a state value nobody named"]
    state = next(s for s in truth["states"]["inbound_delivery"]["states"] if s["value"] == shipped["value"])
    assert shipped["records"] == state["records"]
    back = qd["a transition that is not designed"]
    n = con.execute("SELECT count(*) FROM purchasing.po_status_hist WHERE old_st = 'SE' AND new_st = 'AP'").fetchone()[
        0
    ]
    assert back["records"] == n > 0
    designed = truth["processes"]["purchase_to_delivery"]["designed_path"]
    assert (back["from"], back["to"]) not in list(zip(designed, designed[1:], strict=False))
    two_ways = qd["one metric computed in two ways"]
    defs = truth["query_history"]["definitions"]
    assert [d["rows_returned_each_call"] for d in two_ways["definitions"]] == [
        d["rows_returned_each_call"] for d in defs
    ]
    # Nobody says these facts: not the state, not the way back, not the second way of computing lateness.
    text = _norm(" ".join(s["text"] for s in k["sentences"]))
    assert _norm(state["state"]) not in text
    assert _norm("back to approved") not in text and _norm("rework") not in text
    assert _norm("confirmed delivery date has passed") not in text


def test_us140_knowledge_item_is_built_with_its_topic(truth):
    item = next(i for i in truth["items"] if i["type"] == "knowledge")
    assert item["topic"] == truth["knowledge"]["item"]["topic"] and item["topic"].strip()
    workshop = next(p for p in truth["planned"] if p["id"] == "workshop")
    assert workshop["status"] == "built"
