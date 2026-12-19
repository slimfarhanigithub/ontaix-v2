"""Exercise the T-001 join aggregate on synthetic, read-only relations in local Trino.

Run with python -m trial.check_join_profiles --port 18081. Every test uses the same
two names so that a type cached between checks would return an incorrect profile.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

from ontaix_engine.models.catalog import TableRef
from ontaix_engine.models.profile import JoinProfile
from trial.trino_source import TrinoMetadataSource

LEFT = TableRef(source="synthetic", schema_name="trial", table="lines")
RIGHT = TableRef(source="synthetic", schema_name="trial", table="orders")


@dataclass(frozen=True)
class Case:
    name: str
    left: str
    right: str
    expected: JoinProfile


class Relations(TrinoMetadataSource):
    """Supply generated rows in place of physical tables. No data source is required."""

    def __init__(self, port: int) -> None:
        super().__init__("127.0.0.1", port, "t001_check", frequent_values=False)
        self.calls = 0
        self.case: Case | None = None

    def query(self, sql: str) -> list[tuple]:
        self.calls += 1
        left = '"synthetic"."trial"."lines"'
        right = '"synthetic"."trial"."orders"'
        if self.case is None or sql.count(left) != 1 or sql.count(right) != 1:
            raise ValueError("one aggregate over the two generated relations required")
        sql = sql.replace(left, f"({self.case.left})").replace(right, f"({self.case.right})")
        return super().query(sql)


def _small(name: str, left: list[str | None], right: list[int | None], source: str, target: str) -> Case:
    def relation(values: Sequence[str | int | None], data_type: str) -> str:
        # All values below are local test inputs. A typed empty relation still has a schema.
        rows = (
            ", ".join("(NULL)" if v is None else "('" + str(v).replace("'", "''") + "')" for v in values)
            or "(NULL)"
        )
        where = "" if values else " WHERE false"
        return f"SELECT CAST(v AS {data_type}) AS id FROM (VALUES {rows}) AS data(v){where}"

    keys = {str(v) for v in right if v is not None}
    filled = [v for v in left if v is not None]
    missing = [v for v in filled if v not in keys]
    return Case(
        name,
        relation(left, source),
        relation(right, target),
        JoinProfile(
            rows=len(filled),
            unmatched=len(missing),
            missing_targets=len(set(missing)),
            from_type=source,
            to_type=target,
        ),
    )


def cases() -> Iterator[Case]:
    yield _small("empty", [], [], "varchar(25)", "bigint")
    yield _small("new types", [], [], "timestamp(3)", "decimal(12,2)")
    yield _small("only nulls", [None, None], [None], "varchar", "integer")
    yield _small("empty target", ["12", "12", None, "8"], [], "varchar(2)", "smallint")
    yield _small("no matches", ["001", "4", "4", None], [1, 3], "varchar", "bigint")
    yield _small("duplicates", ["2", "2", "3", "03", None], [None, 2, 2, 3], "varchar(2)", "bigint")
    yield _small("same type", ["1", "-1", "3"], [-1, -1, 1], "integer", "integer")

    # One million rows in 100 blocks. Each block contains 10,000 keys, the last
    # 1,000 missing from the target. Each present key occurs twice on the right.
    yield Case(
        "million",
        """SELECT CAST(a * 1000 + b AS varchar) AS id
           FROM UNNEST(sequence(0, 9)) AS x(a)
           CROSS JOIN UNNEST(sequence(0, 999)) AS y(b)
           CROSS JOIN UNNEST(sequence(1, 100)) AS z(n)""",
        """SELECT CAST(k AS bigint) AS id FROM UNNEST(sequence(0, 8999)) AS t(k)
           CROSS JOIN UNNEST(sequence(1, 2)) AS z(n)""",
        JoinProfile(
            rows=1_000_000, unmatched=100_000, missing_targets=1_000, from_type="varchar", to_type="bigint"
        ),
    )


def run(port: int) -> dict[str, dict]:
    source = Relations(port)
    results = {}
    for case in cases():
        source.case = case
        before = source.calls
        actual = source.join_profile(LEFT, "id", RIGHT, "id")
        if source.calls - before != 1 or actual != case.expected:
            raise ValueError(f"{case.name}: expected one statement and {case.expected}, received {actual}")
        results[case.name] = actual.model_dump()
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=18081)
    print(json.dumps(run(parser.parse_args().port), indent=2))
