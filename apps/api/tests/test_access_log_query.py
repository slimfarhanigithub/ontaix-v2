"""The access log of uvicorn keeps no query string (issue 236): search terms such as `q=` would
otherwise be kept for 30 days in Log Analytics. Method, path and status stay."""

from __future__ import annotations

import logging

from app.main import create_app
from app.utilities.access_log import AccessLogQueryFilter

# The format of uvicorn's access record; its arguments are client, method, path, version, status.
ACCESS_FORMAT = '%s - "%s %s HTTP/%s" %d'


def _record(path: str) -> logging.LogRecord:
    args = ("10.0.0.7:5123", "GET", path, "1.1", 200)
    return logging.LogRecord("uvicorn.access", logging.INFO, __file__, 1, ACCESS_FORMAT, args, None)


def test_issue236_the_access_line_drops_the_query_string():
    record = _record("/api/v2/catalog/search?q=supplier%20late&limit=20")
    assert AccessLogQueryFilter().filter(record) is True
    assert record.getMessage() == '10.0.0.7:5123 - "GET /api/v2/catalog/search HTTP/1.1" 200'


def test_issue236_a_path_without_query_is_unchanged():
    record = _record("/healthz")
    AccessLogQueryFilter().filter(record)
    assert record.getMessage() == '10.0.0.7:5123 - "GET /healthz HTTP/1.1" 200'


def test_issue236_a_record_of_another_shape_passes_untouched():
    record = logging.LogRecord(
        "uvicorn.access", logging.INFO, __file__, 1, "plain %s", ("x?y",), None
    )
    AccessLogQueryFilter().filter(record)
    assert record.getMessage() == "plain x?y"


def test_issue236_the_app_installs_the_filter_on_uvicorn_access():
    create_app()
    access = logging.getLogger("uvicorn.access")
    assert any(isinstance(f, AccessLogQueryFilter) for f in access.filters)
    # The filter is installed once, however often the app is built.
    create_app()
    assert sum(isinstance(f, AccessLogQueryFilter) for f in access.filters) == 1
