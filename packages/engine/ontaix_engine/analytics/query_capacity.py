"""In-process admission shared by all query backends in one worker."""

from collections.abc import Iterator
from contextlib import contextmanager
from threading import Lock


class Busy(RuntimeError):
    """No slot is available for this query."""


class QueryCapacity:
    """Share one instance per process and pass the authenticated tenant key."""

    def __init__(self, total: int, per_tenant: int) -> None:
        if type(total) is not int or type(per_tenant) is not int or not 1 <= per_tenant <= total:
            raise ValueError("Expected positive integer limits with per_tenant at most total")
        self._total = total
        self._per_tenant = per_tenant
        self._lock = Lock()
        self._in_use = 0
        self._by_tenant: dict[str, int] = {}

    @contextmanager
    def admit(self, tenant: str) -> Iterator[None]:
        """Reserve a slot until the body exits, or raise Busy without queueing."""
        if type(tenant) is not str or not tenant or tenant != tenant.strip():
            raise ValueError("Expected a nonempty tenant key without surrounding whitespace")
        with self._lock:
            active = self._by_tenant.get(tenant, 0)
            if self._in_use >= self._total or active >= self._per_tenant:
                raise Busy("Query capacity reached")
            self._by_tenant[tenant] = active + 1
            self._in_use += 1

        # Queries run concurrently. Only the admission counters need the lock.
        try:
            yield
        finally:
            with self._lock:
                self._in_use -= 1
                remaining = self._by_tenant[tenant] - 1
                if remaining:
                    self._by_tenant[tenant] = remaining
                else:
                    del self._by_tenant[tenant]
