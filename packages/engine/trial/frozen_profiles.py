"""One serial, local T-001 experiment on four verified literal VALUES views.

The data, schema, principal, texts and order are fixed. No revision or permission
token exists for normal Ask. Never use this optimization on a live release.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import date
from time import perf_counter_ns
from typing import Self

from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.catalog import Catalog
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native.chat_model import ChatModel
from ontaix_engine.native.native_engine import NativeEngine
from trial import definition_comparison, paired_benchmark
from trial.draft_profiles import TrinoDraftSource
from trial.trino_source import TrinoMetadataSource, validate_plan

# SHA-256 of Trino 484's exact view definition and the native rendered catalog,
# recorded only after checking every ordered row against the sealed generator.
PINS: dict[int, tuple[str, str]] = {
    18233: (
        "116a6389e93b17aae6ede81ceaec5039a009ba4f3b2cfc198e38abfa0b5d5046",
        "095e2145e5e39ca20bead21cd2722f36f0a014e00a0d294c2ebff03dcae5e28d",
    ),
    17011: (
        "aefa0e2a909a751cc0c3ddd2e52f556006ac26eee63395cbabaf0b418d242eaf",
        "2c41771a1df70086271fe665dc5a4831991b4132008e5c02870428bb2101ccde",
    ),
    25579: (
        "25d87574f1ea70cecc45338433f08dcd66e6a14e94e7b897b979abbff34dd442",
        "ec76e96ba1643368ddd1bc13c40c886f5f73c4f0e185f94811934c6ca601e79e",
    ),
    24371: (
        "aec64c78961b63535969d634fd6e66b2156404192120220c2e2ec79cee29592d",
        "c2f06d162de615c5e2368021a63bea897009a054d7260d7265c95e738797f2c8",
    ),
}


def release(name: str) -> Catalog:
    return Catalog.model_validate(definition_comparison.load(name)["catalogs"][1])


def _require(ok: bool) -> None:
    if not ok:
        raise EngineUnavailableError("The synthetic profile batch could not be verified.")


def _allowed(name: str, seed: int) -> bool:
    return (
        name in definition_comparison.STUDIES
        and type(seed) is int
        and (seed in definition_comparison.STUDIES[name][0].SEEDS[:2])
    )


def view_body(name: str, seed: int) -> str:
    """Return a literal SELECT for the disposable checker. No DDL or connection."""
    if not _allowed(name, seed):
        raise ValueError("Unknown synthetic population.")
    columns = release(name).tables[0].columns
    records = definition_comparison.STUDIES[name][0].rows(seed)

    def literal(index: int, value: date | int | str | None) -> str:
        if value is None:
            sql_type = "varchar" if columns[index].type.startswith("varchar") else "date"
            return f"CAST(NULL AS {sql_type})"
        if isinstance(value, date):
            return f"DATE '{value.isoformat()}'"
        if isinstance(value, int):
            return f"BIGINT '{value}'"
        return "'" + value.replace("'", "''") + "'"

    fields = ",".join(column.name for column in columns)
    rows = ",".join("(" + ",".join(literal(i, v) for i, v in enumerate(row)) + ")" for row in records)
    return f"SELECT * FROM (VALUES {rows}) AS t({fields})"


class _Source(TrinoDraftSource):
    def __init__(self, port: int) -> None:
        super().__init__("127.0.0.1", port, "native")
        self.reads = 0
        self.plans = 0

    def identity(self) -> tuple:
        return self._host, self._port, self._user, self._frequent_values

    def query(self, sql: str) -> list[tuple]:
        _require(sql.startswith("SELECT ") and validate_plan(super().query, sql) is None)
        self.reads += 1
        return super().query(sql)

    def plan(self, sql: str) -> str | None:
        self.plans += 1
        return TrinoMetadataSource(self._host, self._port, self._user).plan(sql)


class _NoInference:
    def complete_json(self, system: str, user: str) -> dict:
        raise AssertionError("This pass only measures context preparation.")


@dataclass(frozen=True)
class Measurement:
    context: str
    guard_ns: int
    profile_ns: int
    reads: int
    plans: int
    draft: DraftedQuery | DraftRefused | None


class ProfileBatch:
    """Capture only the context for a complete ordered synthetic series or a prefix."""

    def __init__(self, name: str, seed: int, port: int, *, reuse: bool, reverse: bool = False) -> None:
        if (
            not _allowed(name, seed)
            or type(port) is not int
            or not 1 <= port <= 65535
            or type(reuse) is not bool
            or type(reverse) is not bool
        ):
            raise ValueError("Expected a sealed synthetic profile experiment.")
        doc = definition_comparison.load(name)
        self._catalog = Catalog.model_validate(doc["catalogs"][1])
        self._release = self._catalog.model_copy(deep=True)
        self._source = _Source(port)
        self._bound = self._source
        self._identity = self._source.identity()
        self._view, self._prompt = PINS[seed]
        self._verify_sql = (
            "SELECT lower(to_hex(sha256(to_utf8(view_definition)))) "
            "FROM memory.information_schema.views WHERE table_schema='ops' "
            f"AND table_name='{name}'"
        )
        path = paired_benchmark.ROOT / "prompts.json"
        raw = path.read_text(encoding="utf-8")
        _require(hashlib.sha256(raw.encode()).hexdigest() == paired_benchmark.SUPPORT[path.name])
        suffix = json.loads(raw)["common_suffix"]
        block = doc["glossary_prefix"] + json.dumps(doc["glossary"], separators=(",", ":"))
        pairs = tuple((key, f"{text}\n\n{block} {suffix}") for key, text in doc["questions"].items())
        self._questions = iter(reversed(pairs) if reverse else pairs)
        self._reuse = reuse
        self._cached: tuple[str, Catalog] | None = None
        self._state = "new"
        self.final_guard_ns = 0

    def _guard(self) -> int:
        start = perf_counter_ns()
        _require(self._source is self._bound and self._source.identity() == self._identity)
        _require(self._catalog == self._release)
        _require(self._source.query(self._verify_sql) == [(self._view,)])
        return perf_counter_ns() - start

    def _close(self) -> None:
        self._cached = None
        self._state = "closed"

    def __enter__(self) -> Self:
        if self._state != "new":
            self._close()
            raise EngineUnavailableError("A profile batch may only be entered once.")
        self._state = "ready"
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        try:
            if self._state == "ready" and exc_type is None:
                self.final_guard_ns = self._guard()
        finally:
            self._close()

    def take(self, key: str, model: ChatModel | None = None) -> Measurement:
        """Recheck the literal view each time. A failed series cannot be resumed."""
        try:
            _require(self._state == "ready")
            self._state = "busy"
            entry = next(self._questions, None)
            if entry is None or entry[0] != key:
                raise EngineUnavailableError("Unexpected question in the profile trial.")
            guard_ns = self._guard()
            start = perf_counter_ns()
            read_count = self._source.reads
            plan_count = self._source.plans
            context = self._cached
            if context is None:
                engine = NativeEngine(_NoInference(), self._source)
                context = engine._catalog_context(self._catalog)
            text, typed = context
            _require(typed == self._release and hashlib.sha256(text.encode()).hexdigest() == self._prompt)
            profile_ns = perf_counter_ns() - start
            if self._reuse:
                self._cached = context
            draft = None
            if model is not None:
                # The adapter is private to this question. All validation and planning
                # still go through the selected native implementation, once per attempt.
                class Prepared(NativeEngine):
                    def _catalog_context(self, catalog: Catalog) -> tuple[str, Catalog]:
                        _require(catalog == typed)
                        return text, typed

                adapter = Prepared(model, self._source, max_attempts=1, single_aggregate=True)
                draft = adapter.draft_query(entry[1], self._catalog)
                if isinstance(draft, DraftedQuery):
                    _require(not draft.executed_by_engine and self._source.plans == plan_count + 1)
            _require(self._state == "busy")
            self._state = "ready"
            return Measurement(
                text,
                guard_ns,
                profile_ns,
                self._source.reads - read_count,
                self._source.plans - plan_count,
                draft,
            )
        except BaseException:
            self._close()
            raise


def measure(name: str, seed: int, port: int, *, reuse: bool, reverse: bool) -> dict:
    """Repeat one preparation pass against an already provisioned, sealed loopback fixture."""
    start = perf_counter_ns()
    batch = ProfileBatch(name, seed, port, reuse=reuse, reverse=reverse)
    init_ns = perf_counter_ns() - start
    keys = list(definition_comparison.STUDIES[name][0].QUESTIONS)
    if reverse:
        keys.reverse()
    records = []
    with batch:
        for key in keys:
            sample = batch.take(key)
            _require(sample.draft is None and sample.plans == 0)
            records.append(
                {
                    "id": key,
                    "context": hashlib.sha256(sample.context.encode()).hexdigest(),
                    "guard_ns": sample.guard_ns,
                    "profile_ns": sample.profile_ns,
                    "reads": sample.reads,
                }
            )
    return {
        "name": name,
        "seed": seed,
        "reuse": reuse,
        "reverse": reverse,
        "init_ns": init_ns,
        "records": records,
        "final_guard_ns": batch.final_guard_ns,
        "elapsed_ns": perf_counter_ns() - start,
        "source_reads": batch._source.reads,
    }
