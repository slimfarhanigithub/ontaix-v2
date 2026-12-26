"""Generate isolated Trino fixtures from the extra populations, without model or reference access."""

from datetime import date

from trial.postgres_load import _check
from trial.pressure_samples import examples
from trial.release_view import literal
from trial.typed_requests import TYPES, release


def _value(value, kind: str) -> str:
    if kind == "boolean":
        _check(type(value) is bool)
        return "TRUE" if value else "FALSE"
    if kind == "date":
        return literal(date.fromisoformat(value), kind)
    return literal(value, kind)


def install(d: int, index: int) -> tuple[str, str, str, str]:
    r = release(d)
    source = f"{r.table}_pressure_{index}"
    rows = examples(d)[index]
    names = ",".join(r.fields)
    if rows:
        values = ",".join(
            "(" + ",".join(_value(v, kind) for v, kind in zip(row, TYPES, strict=True)) + ")" for row in rows
        )
        projection = ", ".join(
            f"CAST({n} AS varchar) AS {n}" if t == "varchar" else n
            for n, t in zip(r.fields, TYPES, strict=True)
        )
        body = f"SELECT {projection} FROM (VALUES {values}) AS src({names})"
    else:
        fields = ", ".join(f"CAST(NULL AS {t}) AS {n}" for n, t in zip(r.fields, TYPES, strict=True))
        body = f"SELECT {fields} WHERE FALSE"
    return (
        body,
        f"CREATE TABLE {source} AS ",
        f"SELECT * FROM {source}",
        f"CREATE OR REPLACE VIEW {r.table} SECURITY INVOKER AS ",
    )
