"""The access log without query strings: a filter for uvicorn's `uvicorn.access` logger.

A query string carries what people search for (`q=`) and other values chosen by the caller; the
access log keeps only the method, the path and the status. The filter rewrites the path argument of
uvicorn's access record in place and lets every record through.
"""

from __future__ import annotations

import logging

ACCESS_LOGGER = "uvicorn.access"
# uvicorn logs access as ('%s - "%s %s HTTP/%s" %d', client, method, path_with_query, version,
# status): the path is the third argument of five.
_PATH_ARG = 2
_ACCESS_ARGS = 5


class AccessLogQueryFilter(logging.Filter):
    """Removes the query string from the path of an access record; never drops a record."""

    def filter(self, record: logging.LogRecord) -> bool:
        args = record.args
        if (
            isinstance(args, tuple)
            and len(args) == _ACCESS_ARGS
            and isinstance(args[_PATH_ARG], str)
        ):
            path = args[_PATH_ARG].split("?", 1)[0]
            record.args = (*args[:_PATH_ARG], path, *args[_PATH_ARG + 1 :])
        return True


def install_access_log_filter() -> None:
    """Adds the filter to uvicorn's access logger once."""
    access = logging.getLogger(ACCESS_LOGGER)
    if not any(isinstance(f, AccessLogQueryFilter) for f in access.filters):
        access.addFilter(AccessLogQueryFilter())
