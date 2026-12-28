"""An explicitly contracted format has both positive and negative controls."""

from trial.explicit_study import audit, registered


def test_registered_selection_quality_and_coverage():
    result = audit()
    assert result["total"] == 28
    assert result["matched"] == 16 and result["correct_refusals"] == 12
    assert result["wrong"] == result["false_admissions"] == result["false_refusals"] == 0


def test_all_earlier_bad_proposals_are_vetoed():
    result = registered()
    assert result["reviewed"] == 11
    assert result["vetoed"] == 11
    assert result["requests"] == 24


def test_all_supported_requests_have_reviewable_business_wording():
    from ontaix_engine.analytics.explicit_query import confirm, phrase
    from trial.explicit_study import examples, inputs

    for target in ("trino", "xmla"):
        args = inputs(target)
        for _, selection in examples():
            if selection is not None:
                assert confirm(phrase(selection, *args), selection, *args) == selection


def test_only_the_intended_one_of_sixteen_valid_selections_can_be_confirmed():
    from trial.explicit_study import examples, match, resolve_one

    questions = list(examples())
    proposals = [s for _, s in questions if s is not None]
    assert len(proposals) == 16
    accepted = wrong = unsupported = 0
    for question, wanted in questions:
        for proposal in proposals:
            result = resolve_one(question, proposal)
            if wanted is None:
                assert result is None
                unsupported += 1
            elif not match(wanted, proposal):
                assert result is None
                wrong += 1
            else:
                assert result is not None and match(result[0], wanted)
                accepted += 1
    assert (accepted, wrong, unsupported) == (16, 240, 192)


def test_dense_controls_cover_leap_day_nulls_denied_rows_and_both_orders():
    from datetime import date

    from trial.explicit_scale import SIZE, rows, saved

    sample = list(rows(4096))
    assert len(sample) == 4096 and len(set(sample)) > 1000
    assert {row[0] for row in sample} == {"DENIED", "EAST", "WEST"}
    assert {row[1] for row in sample} == {"A", "B", "C"}
    assert any(row[2] == date(2024, 2, 29) for row in sample)
    assert any(row[3] is None for row in sample) and any(row[4] is None for row in sample)
    assert any(row[3] is not None and row[3] < 0 for row in sample)
    assert max(row[3] for row in sample if row[0] != "DENIED" and row[3] is not None) < 100000
    assert all(row[3] is not None and row[3] >= 10**12 for row in sample if row[0] == "DENIED")
    record = saved()
    assert record["rows_per_order"] == SIZE == 1_000_000
    assert record["denied_per_order"] == 200_000
    assert record["reads"] == 32 and record["mismatches"] == 0
    assert (
        record["forward"]
        == record["reverse"]
        == "598c07142f0af8cc3bc15b867ac9a01790f5aaaa78b8cc41922f6617e57cf47b"
    )
