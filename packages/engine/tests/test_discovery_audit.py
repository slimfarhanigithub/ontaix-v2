"""Audit all reported extra locations, with adversarial control cases for coincident counts."""

import pytest

from trial import discovery_audit as audit


def test_on_the_same_reference_focused_counts_do_not_imply_business_precision() -> None:
    data = audit.load()
    summary = audit.audit(data)
    for name in ("repeat", "native"):
        assert summary[name].suggestions == {"filler": 89, "other": 7, "staging": 1}
        assert summary[name].names == 96
        assert summary[name].flagged_filler == 83
    assert summary["repeat"].checked == 115
    assert summary["native"].checked == 114
    assert summary["nvidia"].checked == 0
    assert summary["nvidia"].suggestions == {"named": 6, "other": 5, "filler": 87, "empty filler": 29}
    assert summary["nvidia"].names == 127
    facts = data["checks"]
    assert sum(x["rows"] for x in facts["objects"].values() if x["role"] == "named") == 800963
    assert len(facts["links"]) == 18
    assert sum(len(row["mixed"]) for row in facts["objects"].values()) == 8
    for use, dated in (("latest", 101), ("past", 103)):
        assert sum(bool(row[use]) for row in facts["objects"].values()) == dated
        assert len(audit.age_flags(facts["objects"], use)) == 87
    assert audit.age_flags(facts["objects"], "latest") == audit.age_flags(facts["objects"], "past")


def test_flags_on_a_creation_date_or_optional_field_need_context() -> None:
    data = audit.load()
    c = data["checks"]["controls"]
    assert c["null_block_flag"] == 1252 and c["active_without_expiry"] == 99
    assert c["arrived_incomplete"] == c["confirmation_null_disagreement"] == c["blank_notes"] == 0
    assert c["missing_quantities"] == 144 and c["zero_quantities"] == 428
    assert c["missing_notes"] == 768
    assert sum(c["missing_receipt_by_state"].values()) == 1200
    assert sum(c["missing_ship_by_state"].values()) == 720


@pytest.mark.parametrize(
    "case",
    [
        "digest",
        "time",
        "same_count_wrong_column",
        "same_count_wrong_target",
        "missing_target",
        "matched",
        "wrong_numeric_type",
        "duplicate",
        "missing",
        "omitted",
        "staging",
        "extra",
        "legacy_target",
        "changed_seed",
        "filtered",
        "vendor_name",
        "source",
        "missing_count",
        "link",
        "files",
        "extra_column",
        "legacy_wrong",
    ],
)
def test_changed_proposals_and_evidence_cannot_be_credited(case: str) -> None:
    data = audit.load()
    facts = data["checks"]
    items = facts["objects"]
    latest = data["repeat"]["result"]
    other = latest["new_concepts"]
    flags = latest["defects"]
    target = next(f for f in flags if f["kind"] == "orphans")
    if case == "digest":
        facts["decoded_sha256"] = "0" * 64
    elif case == "time":
        items["erp.masterdata.plant"]["latest"][1] = "2026-01-01 01:00:00"
    elif case == "same_count_wrong_column":
        target["column"] = "invoice_line_id"
    elif case == "same_count_wrong_target":
        target["target"]["table"]["schema_name"] = "other"
    elif case == "missing_target":
        target["target"] = None
    elif case == "matched":
        target["target"]["matched"] += 1
    elif case == "wrong_numeric_type":
        flags[0]["count"] = float(flags[0]["count"])
    elif case == "duplicate":
        flags[-1] = flags[-2]
    elif case == "missing":
        flags.pop()
    elif case == "omitted":
        other.pop()
        data["repeat"]["new_concepts_proposed"] -= 1
    elif case == "staging":
        items["contracts.files.price_lists_raw"]["role"] = "other"
    elif case == "extra":
        other[-1] = other[0]
    elif case == "legacy_target":
        data["native"]["result"]["joins"][-1]["to_column"] = "wrong"
    elif case == "changed_seed":
        facts["seed"] += 1
    elif case == "filtered":
        items["fin.dbo.budget"]["past"] = None
    elif case == "vendor_name":
        data["nvidia"]["result"]["new_concepts"][0]["name"] = "unarchived"
    elif case == "source":
        other[0]["table"]["source"] = "wms"
    elif case == "missing_count":
        items["erp.masterdata.vendor"]["columns"]["blk_flg"]["filled"] += 1
    elif case == "link":
        facts["links"][-1]["matched"] -= 1
    elif case == "files":
        facts["files_sha256"] = ""
    elif case == "extra_column":
        facts["controls"]["sql"] = "untrusted"
    else:
        data["native"]["result"]["defects"][0]["count"] += 10
    with pytest.raises(ValueError):
        audit.audit(data)
