"""An XMLA Execute fragment must keep the statement and all parameter values separate."""

from dataclasses import replace
from xml.etree import ElementTree as ET

import pytest

from ontaix_engine.analytics.query_targets import XMLA
from trial.query_target_study import SCOPES, grid, render

NS = "{urn:schemas-microsoft-com:xml-analysis}"


def test_xmla_execute_fragment_roundtrip():
    count = 0
    for selection in grid():
        for scope in SCOPES:
            _, plan = render(selection, scope)
            root = ET.fromstring(XMLA.execute_element(plan))
            assert root.tag == NS + "Execute"
            assert [c.tag for c in root] == [NS + "Command", NS + "Properties", NS + "Parameters"]
            statement = root.findtext(f"{NS}Command/{NS}Statement")
            assert statement is not None
            assert statement == plan.statement and statement.startswith("EVALUATE ")
            assert "EAST" not in statement and "WEST" not in statement
            assert root.findtext(f"{NS}Properties/{NS}PropertyList/{NS}Format") == "Tabular"
            pairs = [
                (p.findtext(NS + "Name"), p.findtext(NS + "Value"))
                for p in root.findall(f"{NS}Parameters/{NS}Parameter")
            ]
            assert pairs == list(plan.xmla_parameters().items())
            count += 1
    assert count == 120


def test_no_wrong_language_changed_statement_or_lost_parameter():
    sql, dax = render(next(grid()), SCOPES[0])
    for altered in (
        sql,
        replace(dax, arguments=()),
        replace(dax, arguments=("WEST",)),
        replace(dax, statement=dax.statement + ' EVALUATE ROW("x",1)'),
    ):
        with pytest.raises(ValueError):
            XMLA.execute_element(altered)
