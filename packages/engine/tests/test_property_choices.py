"""Rule-based arbitration on two frozen sets of property suggestions, without answer keys."""

from __future__ import annotations

import pytest

from ontaix_engine.models.candidates import ConceptCandidate, DiscoveryResult, PropertyCandidate
from ontaix_engine.models.catalog import TableRef
from ontaix_engine.models.scope import ConceptSpec
from trial import hybrid

TABLE = TableRef(source="events", schema_name="audio", table="tracks")
OTHER = TABLE.model_copy(update={"table": "notes"})
TRACK = ConceptCandidate(concept="Track", table=TABLE, key=("track_id",))


def proposals(engine: str, items: dict[str, str]) -> DiscoveryResult:
    return DiscoveryResult(
        engine=engine,
        concepts=(TRACK,),
        properties=tuple(
            PropertyCandidate(concept="Track", property=name, table=TABLE, column=column)
            for name, column in items.items()
        ),
    )


def compare(
    a: dict[str, str], b: dict[str, str], names: tuple[str, ...], *, names_trial: bool = False
) -> dict[str, str]:
    selected = hybrid.resolve(
        proposals("nvidia-auto-ontology", a),
        proposals("native", b),
        (ConceptSpec(name="Track", properties=names),),
        names_trial=names_trial,
    )
    locations = {p.property: p.column for p in selected.result.properties}
    assert len(locations) == len(selected.result.properties) == len(set(locations.values()))
    assert set(selected.sources) == {("Track", label) for label in names}
    assert set(locations) == {label for (_, label), source in selected.sources.items() if source != "review"}
    return locations


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ("published_on", "minutes_per_take", "minutes_per_take"),
        ("studioId", "track_id", "studioId"),
        ("box_1", "box_2", None),
        ("studio_id", "studio_id_old", "studio_id"),
        ("studio_id_first", "studioIDLast", None),
        ("xstudio_id", "id_code", None),
    ],
)
def test_the_separate_name_trial_uses_whole_words_on_either_side(
    a: str, b: str, expected: str | None
) -> None:
    name = "Minutes per take" if a == "published_on" else "Studio ID"
    verdict = {} if expected is None else {name: expected}
    for left, right in ((a, b), (b, a)):
        assert compare({name: left}, {name: right}, (name,), names_trial=True) == verdict


def test_a_collision_with_a_fallback_cannot_silently_duplicate_a_column() -> None:
    a = {"Duration": "artist"}
    b = {"Creator": "artist", "Duration": "seconds"}
    names = ("Duration", "Creator")
    assert compare(a, b, names) == compare(b, a, names) == {"Creator": "artist", "Duration": "seconds"}


def test_agreement_and_ownership_are_distinguished_even_for_equal_objects() -> None:
    a = {"Creator": "artist", "Duration": "artist"}
    b = {"Creator": "artist", "Duration": "seconds"}
    selection = hybrid.resolve(
        proposals("nvidia-auto-ontology", a),
        proposals("native", b),
        (ConceptSpec(name="Track", properties=("Duration", "Creator", "Album")),),
    )
    assert selection.sources == {
        ("Track", "Creator"): "agreement",
        ("Track", "Duration"): "native",
        ("Track", "Album"): "review",
    }
    assert {p.column for p in selection.result.properties} == {"artist", "seconds"}
    assert selection.result.defects == ()


def test_only_requested_labels_on_the_scoped_parent_are_eligible() -> None:
    vendor = proposals("nvidia-auto-ontology", {"Status": "status", "Private": "hidden", "Title": "title"})
    native = proposals("native", {"Creator": "artist", "Private": "hidden"})
    vendor = vendor.model_copy(
        update={
            "properties": tuple(
                p.model_copy(update={"table": OTHER}) if p.property == "Title" else p
                for p in vendor.properties
            )
        }
    )
    spec = ConceptSpec(name="Track", properties=("Status", "Title", "Creator", "Missing"))
    result = hybrid.resolve(vendor, native, (spec,))
    assert result.sources == {
        ("Track", "Status"): "nvidia",
        ("Track", "Title"): "review",
        ("Track", "Creator"): "native",
        ("Track", "Missing"): "review",
    }
    assert {p.column for p in result.result.properties} == {"status", "artist"}
    without_scope = hybrid.resolve(vendor, native, ()).result
    assert not without_scope.properties and not without_scope.concepts


def test_both_claiming_the_same_column_for_distinct_names_requires_review() -> None:
    a = {"Duration": "ms", "Length": "ms"}
    assert compare(a, a, ("Duration", "Length")) == {}


def test_multiple_candidates_for_the_same_label_are_not_resolved_by_order() -> None:
    vendor = proposals("nvidia-auto-ontology", {"Title": "title"})
    native = proposals("native", {"Title": "title"})
    alt = vendor.properties[0].model_copy(update={"column": "other"})
    with pytest.raises(ValueError, match="ambiguous"):
        hybrid.resolve(
            vendor.model_copy(update={"properties": (*vendor.properties, alt)}),
            native,
            (ConceptSpec(name="Track", properties=("Title",)),),
        )


def test_a_matching_name_alone_cannot_choose_between_current_and_imported_fields() -> None:
    for old, new in (("studio_id", "s24"), ("album_title", "track_name")):
        name = old.replace("_", " ").title()
        assert compare({name: old}, {name: new}, (name,)) == {}
        assert compare({name: new}, {name: old}, (name,)) == {}


def test_overlapping_alternatives_do_not_decide_each_other() -> None:
    left = {"Title": "old_text", "Artist": "caption"}
    right = {"Title": "caption", "Artist": "author"}
    assert compare(left, right, ("Title", "Artist")) == {}


def test_unrequested_duplicates_cannot_disrupt_a_valid_choice() -> None:
    vendor = proposals("nvidia-auto-ontology", {"Status": "status", "Private": "hidden"})
    vendor = vendor.model_copy(update={"properties": (*vendor.properties, vendor.properties[1])})
    native = proposals("native", {})
    result = hybrid.resolve(vendor, native, (ConceptSpec(name="Track", properties=("Status",)),))
    assert result.sources == {("Track", "Status"): "nvidia"}
