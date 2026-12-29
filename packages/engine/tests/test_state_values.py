"""Explicit state labels and stored strings must stay together on the binding line."""

import json

import pytest
import sqlglot
from sqlglot import exp

from ontaix_engine.models.draft import DraftedQuery
from ontaix_engine.native.native_engine import NativeEngine
from tests.test_draft_hints import CATALOG, PROP, SQL, Changing, FakeModel


def _render(states: tuple[tuple[str, str], ...]) -> str:
    source = Changing()
    prop = PROP.model_copy(update={"states": states})
    catalog = CATALOG.model_copy(update={"properties": (prop,)})
    model = FakeModel([{"answerable": True}, {"answerable": True, "sql": SQL}])
    engine = NativeEngine(model, source)
    assert engine.check_answerable("How many?", catalog).answerable
    assert isinstance(engine.draft_query("How many?", catalog), DraftedQuery)
    assert not source.requests and source.planned == [SQL]
    answer, draft = model.prompts
    assert answer == draft
    detail = answer.split("status varchar; states ", 1)[1].removesuffix("\n\nQuestion: How many?")
    assert len(detail.splitlines()) == 1
    return detail


@pytest.mark.parametrize(
    "value", ["", "007", "O'Brien", "'A'", "''", " 'a''b' ", "Québec", "東京", "7, 8", "a=b", "C:\\Bay", "5%"]
)
def test_a_printable_stored_value_is_an_exact_trino_string(value: str) -> None:
    rendered = _render((("Complete", value),))
    assert rendered.startswith("Complete = ")
    (tree,) = sqlglot.parse("SELECT " + rendered.removeprefix("Complete = "), read="trino")
    assert isinstance(tree, exp.Select)
    (literal,) = tree.selects
    assert isinstance(literal, exp.Literal) and literal.is_string and literal.this == value


@pytest.mark.parametrize(
    "split",
    ["\n", "\r", "\r\n", "\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029", "\t", "\0"],
)
@pytest.mark.parametrize("field", ["name", "value"])
def test_unprintable_inputs_cannot_split_a_state_mapping(split: str, field: str) -> None:
    state = ("In" + split + "transit", "T") if field == "name" else ("Complete", "O'Brien" + split + "Depot")
    pair = (state, ("Unknown", "?"))
    rendered = _render(pair)
    parsed = json.loads(rendered.removeprefix("JSON "))
    assert parsed == [{"label": name, "value": value} for name, value in pair]


@pytest.mark.parametrize(
    "label", ["Available, Reserved", "Active = 1", "Stage | definition", "A; B", "", " Held "]
)
def test_ambiguous_names_have_separate_json_fields(label: str) -> None:
    states = ((label, "O'Brien"), ("Held", "H"))
    rendered = _render(states)
    assert json.loads(rendered.removeprefix("JSON ")) == [
        {"label": name, "value": value} for name, value in states
    ]


def test_simple_state_mappings_retain_the_original_prompt() -> None:
    assert _render((("In transit", "T"), ("Complete", "C"))) == "In transit = 'T', Complete = 'C'"
