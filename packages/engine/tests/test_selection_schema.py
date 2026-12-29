"""An opt-in constraint may narrow model syntax. It never grants access."""

import json

import pytest

from ontaix_engine.analytics.business_query import Selection
from ontaix_engine.analytics.selection_schema import selection_schema


def test_constrained_choices_are_scoped_by_the_provided_catalog():
    schema = selection_schema(dict(metrics=["net"], dimensions={"team": "member", "day": "date"}))
    empty, query = schema["oneOf"]
    assert empty == dict(type="object", properties={}, additionalProperties=False)
    assert not query["additionalProperties"]
    p = query["properties"]
    assert p["metric"]["enum"] == ["net"]
    assert p["group_by"]["items"]["enum"] == ["team", "day"]
    assert p["filters"]["items"]["properties"]["key"]["enum"] == ["team"]
    assert p["period"]["oneOf"][0]["properties"]["key"]["enum"] == ["day"]
    assert "sql" not in json.dumps(schema) and "tenant" not in json.dumps(schema)
    assert "arguments" not in query["required"]


def test_catalog_with_no_dimensions_has_no_filters_or_ranking():
    shape = selection_schema(dict(metrics=["total"], dimensions={}))["oneOf"][1]
    assert set(shape["properties"]) == {"metric"}
    assert shape["required"] == ["metric"]


@pytest.mark.parametrize(
    "catalog",
    [
        {},
        dict(metrics=[], dimensions={}),
        dict(metrics=["a", "a"], dimensions={}),
        dict(metrics=["a"], dimensions={"a": "date"}),
        dict(metrics=["a"], dimensions={"X": "raw"}),
        dict(metrics=["a;DROP"], dimensions={}),
        dict(metrics=["a"], dimensions={}, sql="raw"),
    ],
)
def test_bad_capabilities_fail_closed(catalog):
    with pytest.raises(ValueError):
        selection_schema(catalog)


def test_schema_never_replaces_strict_runtime_validation():
    with pytest.raises(ValueError):
        Selection.model_validate_json('{"metric":"net","top":1,"group_by":[]}')
