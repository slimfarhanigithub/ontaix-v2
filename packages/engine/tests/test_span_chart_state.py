"""The chart's shared state: identical requests give identical public answers, in any order.

Every test starts from a fresh state (span_chart.clear) to reproduce first use. A decision in
progress is local to the context deciding it; only completed results are published, and the
guard is unwound on exceptions. Questions are invented for QA over the weather fixture.
"""

import threading

import pytest

from tests.test_span_chart import _exact
from tests.test_span_normal import _admitted
from trial import span_chart, span_normal, span_path
from trial.portable_fixtures import binding
from trial.span_chart import _MISSING, _Results
from trial.span_eval import evaluate
from trial.suggestion_catalog import compact

QUESTIONS = (
    "How many weather stations recorded exactly two Drifts?",
    "How many weather stations recorded more than one Drift and no Leaks?",
    "How many weather stations recorded multiple Drift checks on at least one day?",
)
_WAIT = 600


def _schema(q: str, r) -> str:
    return compact(span_path.request(q, r))


def _forms(q: str, r) -> set[str]:
    branches = span_path.request(q, r)["response_schema"]["oneOf"]
    return {name for b in branches for name in b.get("properties", {})}


def _control(q: str, r) -> str:
    span_chart.clear()
    found = _schema(q, r)
    span_chart.clear()
    return found


@pytest.mark.parametrize("q", QUESTIONS)
def test_the_serial_request_offers_a_choice_and_a_skip(q):
    r = binding(53)
    span_chart.clear()
    forms = _forms(q, r)
    assert "choice" in forms and "skip" in forms and "missing" not in forms


@pytest.mark.parametrize("q", QUESTIONS)
def test_a_decision_in_progress_is_invisible_to_another_thread(q):
    r = binding(53)
    control = _control(q, r)
    seen: dict[str, object] = {}
    inside, done = threading.Event(), threading.Event()

    def deciding():
        with span_chart.deciding(q, r):
            # The deciding context itself reads the lexical form while it decides.
            seen["inside"] = span_normal.normalize(q, r).chart
            inside.set()
            done.wait(_WAIT)
        seen["after"] = _schema(q, r)

    def other():
        inside.wait(_WAIT)
        try:
            seen["other"] = _schema(q, r)
        finally:
            done.set()

    threads = [threading.Thread(target=deciding), threading.Thread(target=other)]
    for x in threads:
        x.start()
    for x in threads:
        x.join(_WAIT)
    assert seen["inside"] is False
    assert seen["other"] == control and seen["after"] == control


@pytest.mark.parametrize("q", QUESTIONS)
def test_concurrent_first_requests_agree(q):
    r = binding(53)
    control = _control(q, r)
    start = threading.Barrier(4)
    results: list[str] = []
    lock = threading.Lock()

    def ask():
        start.wait(_WAIT)
        found = _schema(q, r)
        with lock:
            results.append(found)

    threads = [threading.Thread(target=ask) for _ in range(4)]
    for x in threads:
        x.start()
    for x in threads:
        x.join(_WAIT)
    assert len(results) == 4 and set(results) == {control}


@pytest.mark.parametrize("q", QUESTIONS)
def test_a_legacy_probe_before_the_first_request_leaves_nothing_behind(q):
    r = binding(53)
    control = _control(q, r)
    assert span_chart.legacy_reads(q, r) is False
    assert span_chart.legacy_reads(q, r) is False  # the probe is repeatable
    assert span_normal.normalize(q, r).chart
    assert _schema(q, r) == control


def test_an_exception_inside_a_decision_unwinds_its_guard():
    r = binding(53)
    q = QUESTIONS[0]
    control = _control(q, r)
    with pytest.raises(RuntimeError):
        with span_chart.deciding(q, r):
            assert not span_normal.normalize(q, r).chart
            raise RuntimeError("interrupted")
    assert span_normal.normalize(q, r).chart and _schema(q, r) == control


def test_releases_never_share_a_decision():
    q = QUESTIONS[0]
    for first, second in ((51, 53), (53, 51)):
        span_chart.clear()
        found = {d: span_normal.normalize(q, binding(d)).chart for d in (first, second)}
        assert found == {51: False, 53: True}


def test_the_shared_results_are_bounded_and_publish_the_first_completed_value():
    store = _Results(2)
    assert store.put(("a", "r"), 1) == 1
    assert store.put(("a", "r"), 2) == 1  # a duplicate computation never replaces a result
    store.put(("b", "r"), 3)
    assert store.get(("a", "r")) == 1  # read: most recently used
    store.put(("c", "r"), 4)
    assert len(store) == 2 and store.get(("b", "r")) is _MISSING  # the oldest entry evicted
    assert store.get(("a", "r")) == 1 and store.get(("c", "r")) == 4
    store.clear()
    assert len(store) == 0


def test_public_admission_is_the_same_after_concurrent_first_use():
    r = binding(53)
    q = QUESTIONS[0]
    span_chart.clear()
    threads = [threading.Thread(target=_schema, args=(q, r)) for _ in range(3)]
    for x in threads:
        x.start()
    for x in threads:
        x.join(_WAIT)
    rows = _exact("D", "W")
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, rows) == 1 for p in admitted)
