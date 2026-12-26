"""Evidence sharing in a single frozen comparison is independent of verification order."""

from datetime import datetime
from itertools import permutations

import pytest

from ontaix_engine.models.candidates import ConceptCandidate, DiscoveryResult, JoinCandidate
from ontaix_engine.models.catalog import TableRef
from ontaix_engine.models.profile import JoinProfile
from tests.test_native_references import KEY, PAIR, REF, SOURCE, TARGET, Source, _entry, _match
from trial import hybrid
from trial.run_hybrid import FrozenProbes

NOW = datetime(2026, 12, 1)
JOIN = JoinCandidate(
    from_table=SOURCE, from_column=REF, to_table=TARGET, to_column=KEY, confirmed_by_data=False
)
CONCEPT = ConceptCandidate(concept="Account", table=TARGET, key=(KEY,))


def _source() -> Source:
    source = Source(_entry(SOURCE, REF, "varchar", 3, 2), _entry(TARGET, KEY, "bigint", 2, 2))
    source.joins[PAIR] = _match()
    return source


@pytest.mark.parametrize("order", list(permutations(("hybrid", "native", "vendor"))))
def test_three_checks_retain_their_own_findings_and_submissions(order: tuple[str, ...]) -> None:
    source = _source()
    tables = {t.ref: t for t in source.tables((SOURCE, TARGET))}
    profiles = {t.ref: source.profile(t) for t in tables.values()}
    # A probe inferred from the scoped key and two named joins ask for the same counts.
    proposals = {
        name: DiscoveryResult(engine=name, concepts=(CONCEPT,), joins=() if name == "native" else (JOIN,))
        for name in order
    }
    reference = {name: hybrid.verify(proposals[name], source, tables, profiles, NOW) for name in order}
    assert source.probes == [PAIR] * 3 and not reference["native"].joins
    assert all(result.defects for result in reference.values())
    for share in (False, True):
        source.probes.clear()
        reader = FrozenProbes(source, enabled=share)
        seen = {name: hybrid.verify(proposals[name], reader, tables, profiles, NOW) for name in order}
        assert seen == reference
        assert reader.requests == 3 and reader.reused == (2 if share else 0)
        assert source.probes == [PAIR] * (1 if share else 3)


@pytest.mark.parametrize("wrong", ["missing", "table", "profile", "column"])
def test_warm_probes_cannot_skip_inventory_validation(wrong: str) -> None:
    source = _source()
    reader = FrozenProbes(source)
    tables = {t.ref: t for t in source.tables((SOURCE, TARGET))}
    profiles = {t.ref: source.profile(t) for t in tables.values()}
    proposal = DiscoveryResult(engine="test", joins=(JOIN,))
    assert hybrid.verify(proposal, reader, tables, profiles, NOW).joins
    if wrong == "missing":
        del tables[TARGET]
    elif wrong == "table":
        tables[TARGET] = tables[SOURCE]
    elif wrong == "profile":
        profiles[TARGET] = profiles[TARGET].model_copy(update={"table": SOURCE})
    else:
        tables[TARGET] = tables[TARGET].model_copy(update={"columns": ()})
    with pytest.raises(ValueError, match="inventory"):
        hybrid.verify(proposal, reader, tables, profiles, NOW)
    assert reader.requests == 1 and source.probes == [PAIR]


def test_an_unavailable_probe_does_not_create_evidence() -> None:
    class Flaky:
        calls = 0

        def join_profile(
            self, from_table: TableRef, from_column: str, to_table: TableRef, to_column: str
        ) -> JoinProfile:
            self.calls += 1
            if self.calls == 1:
                raise TimeoutError
            return _match(rows=0)

    source = Flaky()
    reader = FrozenProbes(source)
    with pytest.raises(TimeoutError):
        reader.join_profile(*PAIR)
    assert reader.join_profile(*PAIR) == reader.join_profile(*PAIR) == _match(rows=0)
    assert (source.calls, reader.reused) == (2, 1)


def test_same_dotted_spelling_and_case_variants_remain_different() -> None:
    source = _source()
    a = TableRef(source="events", schema_name="may.2026", table="runs")
    b = TableRef(source="events.may", schema_name="2026", table="runs")
    assert a.qualified == b.qualified and a != b
    reader = FrozenProbes(source)
    pairs = [(a, REF, b, KEY), (b, REF, a, KEY), (a, REF.upper(), b, KEY), (a, REF, b, KEY.upper())]
    for n, pair in enumerate(pairs):
        source.joins[pair] = _match(rows=n)
    for pair in pairs + pairs[::-1]:
        assert reader.join_profile(*pair) == source.joins[pair]
    assert source.probes == pairs and reader.reused == len(pairs)


def test_reuse_does_not_expand_the_eight_reference_limit() -> None:
    sources = [SOURCE.model_copy(update={"table": f"dispatch_{n}"}) for n in range(9)]
    source = Source(
        *(_entry(s, REF, "varchar", 3, 2) for s in sources),
        _entry(TARGET, KEY, "bigint", 2, 2),
    )
    tables = {t.ref: t for t in source.tables((*sources, TARGET))}
    profiles = {t.ref: source.profile(t) for t in tables.values()}
    result = DiscoveryResult(engine="trial", concepts=(CONCEPT,))
    for s in sources:
        source.joins[s, REF, TARGET, KEY] = _match()
    reader = FrozenProbes(source)
    reader.join_profile(sources[0], REF, TARGET, KEY)
    checked = hybrid.verify(result, reader, tables, profiles, NOW)
    assert [f.table for f in checked.defects] == sources[:8]
    assert len(source.probes) == 8 and reader.requests == 9 and reader.reused == 1


@pytest.mark.parametrize("wrong", ["missing", "table", "profile", "column", "type"])
def test_warm_inferred_reference_cannot_outlive_its_inventory(wrong: str) -> None:
    source = _source()
    reader = FrozenProbes(source)
    tables = {t.ref: t for t in source.tables((SOURCE, TARGET))}
    profiles = {t.ref: source.profile(t) for t in tables.values()}
    proposal = DiscoveryResult(engine="test", concepts=(CONCEPT,))
    assert hybrid.verify(proposal, reader, tables, profiles, NOW).defects
    if wrong == "missing":
        del tables[SOURCE]
    elif wrong == "table":
        tables[SOURCE] = tables[TARGET]
    elif wrong == "profile":
        profiles[SOURCE] = profiles[SOURCE].model_copy(update={"table": TARGET})
    elif wrong == "type":
        tables[SOURCE], _ = _entry(SOURCE, REF, "integer", 3, 2)
    else:
        tables[SOURCE] = tables[SOURCE].model_copy(update={"columns": ()})
    with pytest.raises(ValueError, match="inventory"):
        hybrid.verify(proposal, reader, tables, profiles, NOW)
    assert reader.requests == 1 and source.probes == [PAIR]


def test_replay_reports_the_control_that_submitted_each_read(monkeypatch: pytest.MonkeyPatch) -> None:
    from ontaix_engine.models.catalog import Catalog
    from ontaix_engine.models.scope import ConceptSpec
    from trial import run_hybrid as replay

    model = DiscoveryResult(
        engine="trial",
        concepts=(CONCEPT, ConceptCandidate(concept="Posting", table=SOURCE)),
        joins=(JOIN.model_copy(update={"relationship": "account"}),),
    )
    specs = tuple(ConceptSpec(name=c.concept) for c in model.concepts)
    source = _source()
    readers: list[Source] = []

    class Reader(Source):
        @property
        def calls(self) -> int:
            return len(self.probes)

    def connect(port: int, user: str) -> Reader:
        assert user in ("native", "t001_check")
        reader = Reader(*((t, source.profile(t)) for t in source.tables((SOURCE, TARGET))))
        reader.joins.update(source.joins)
        readers.append(reader)
        return reader

    monkeypatch.setattr(replay, "Source", connect)
    monkeypatch.setattr(replay, "_discovery", lambda name, doc: (model, 2))
    monkeypatch.setattr(replay, "_drafts", lambda name, doc: {})
    monkeypatch.setattr(replay, "_summary", lambda result, doc: result.model_dump())
    monkeypatch.setattr(replay.common, "run_info", lambda name: {"run": name})
    monkeypatch.setattr(replay.common, "scope_tables", lambda reader: (SOURCE, TARGET))
    monkeypatch.setattr(replay.truth, "concept_specs", lambda doc: specs)
    monkeypatch.setattr(replay.truth, "release_catalog", lambda doc: Catalog(concepts=(), properties=()))
    monkeypatch.setattr(replay.questions, "build", lambda doc: [])

    doc = {"generator": {"as_of": NOW.isoformat(), "data_sha256": "a" * 64}}
    direct = replay.run(doc, 18087, None)
    shared = replay.run(doc, 18087, None, frozen_joins=True)
    assert direct["run"] == "hybrid-replay" and shared["run"] == "hybrid-replay-frozen"
    assert all(shared[k] == direct[k] for k in ("hybrid", "native_verified", "nvidia_verified"))
    for data, enabled in ((direct, False), (shared, True)):
        assert data["join_probes"]["frozen"] is enabled
        for arm, field in (
            ("hybrid", "hybrid_join_checks"),
            ("native", "native_control"),
            ("nvidia", "nvidia_control"),
        ):
            reused = int(enabled and arm != "hybrid")
            assert data["join_probes"]["controls"][arm] == {
                "requests": 1,
                "reused": reused,
                "submitted": 1 - reused,
            }
            assert data["statements"][field] == 1 - reused

    source.joins[PAIR] = _match(unmatched=1, missing_targets=1)
    fresh = replay.run(doc, 18087, None, frozen_joins=True)
    assert fresh["hybrid"]["defects"] != shared["hybrid"]["defects"]
    assert [len(r.probes) for r in readers] == [3, 0, 1, 0, 1, 0]
