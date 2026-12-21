"""Run only the pinned synthetic SQL without external access or provider credentials."""

from __future__ import annotations

import base64
import json
import subprocess
import time
from contextlib import closing, contextmanager
from datetime import date
from pathlib import Path

from trial.calendar_engines import PASSES, VERSIONS, registered, verify_source
from trial.contributor_study import bank
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact
from trial.typed_requests import TYPES


@contextmanager
def postgres():
    command = [
        "docker",
        "run",
        "-i",
        "--rm",
        "--network",
        "none",
        "--pull=never",
        "--read-only",
        "--user",
        "postgres",
        "--cap-drop=ALL",
        "--security-opt",
        "no-new-privileges",
        "--cpus",
        "1",
        "--memory",
        "1g",
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,size=384m,mode=1777",
        "--label",
        "ontaix.study=calendar-comparison-e1a14ae",
        "--entrypoint",
        "bash",
        "postgres:16.10-bookworm",
        "-ec",
        (
            'set -euo pipefail\nexport PATH="/usr/lib/postgresql/16/bin:$PATH" LANG=C LC_'
            "ALL=C PGHOST=/tmp PAGER=cat\numask 077\ninitdb -D /tmp/pgdata -E UTF8 --no-lo"
            "cale --auth-local=trust --auth-host=reject >/tmp/init.log\npg_ctl -D /tmp/pg"
            "data -l /tmp/start.log -o \"-c listen_addresses='' -k /tmp -c max_parallel_w"
            'orkers_per_gather=0 -c jit=off" -w start >/dev/null\ncreatedb memory\npsql -X'
            " -qAt -v ON_ERROR_STOP=1 -d memory -c 'CREATE ROLE scoped_reader NOLOGIN NO"
            "SUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT; REVOKE CREATE,TEMPORARY ON DAT"
            "ABASE memory FROM PUBLIC; REVOKE CREATE ON SCHEMA public FROM PUBLIC;'\nexpo"
            'rt PGOPTIONS="-c statement_timeout=10000"\npsql -X -qAt -v ON_ERROR_STOP=off'
            " -P pager=off -d memory\npg_ctl -m fast -D /tmp/pgdata -w stop >/dev/null"
        ),
    ]
    with subprocess.Popen(
        command, encoding="utf-8", stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
    ) as proc:
        writer, reader = proc.stdin, proc.stdout
        if writer is None or reader is None:
            raise RuntimeError("Missing PostgreSQL pipes")

        def ask(sql):
            writer.write(sql + ";\n\\echo _END :SQLSTATE\n")
            writer.flush()
            received = []
            while True:
                line = reader.readline().rstrip("\r\n")
                if not line and proc.poll() is not None:
                    raise RuntimeError(("PG closed", proc.returncode, received[:2]))
                if line.startswith("_END "):
                    return line.split()[1], received
                received.append(line)

        try:
            yield ask
        finally:
            writer.close()
            proc.wait(timeout=25)
            if proc.returncode:
                raise RuntimeError("PostgreSQL reader failed", proc.returncode)


def load_data(engine, db, d, rows, phase):
    r = bank(d).release(d)
    table = r.table
    columns = ",".join(f"{k} {t}" for k, t in zip(r.fields, TYPES, strict=True))
    ddl = f"CREATE SCHEMA ops; CREATE TABLE {table} ({columns})"
    select = f"SELECT * FROM {table} ORDER BY {r.fields[0]}"
    values = rows if phase == "first" else rows[::-1]
    if engine == "postgres":

        def setup(sql):
            state, lines = db(sql)
            _check(state == "00000")
            return lines

        setup("BEGIN; " + ddl)
        raw = compact([dict(zip(r.fields, row, strict=True)) for row in values]).encode()
        encoded = base64.b64encode(raw).decode("ascii")
        setup(
            f"INSERT INTO {table} SELECT * FROM jsonb_to_recordset("
            f"convert_from(decode('{encoded}','base64'),'UTF8')::jsonb) AS a({columns})"
        )
        setup(
            "GRANT USAGE ON SCHEMA ops TO scoped_reader; "
            f"GRANT SELECT ON {table} TO scoped_reader; SET LOCAL ROLE scoped_reader"
        )
        _check(setup("SELECT current_user") == ["scoped_reader"])
        loaded = list(
            map(
                json.loads,
                setup(f"SELECT json_build_array({','.join(r.fields)}) FROM {table} ORDER BY {r.fields[0]}"),
            )
        )
    else:
        db.execute("BEGIN; " + ddl)
        if values:
            db.executemany(f"INSERT INTO {table} VALUES (?,?,?,?,?,?,?,?,?)", values)
        loaded = [
            [x.isoformat() if type(x) is date else x for x in row] for row in db.execute(select).fetchall()
        ]
    return verify_source(rows, loaded)


def measure(engine, db, sql):
    error = None
    if engine == "postgres":
        _check(db("SAVEPOINT answer")[0] == "00000")
        start = time.perf_counter_ns()
        state, lines = db(sql)
        elapsed = time.perf_counter_ns() - start
        if state != "00000":
            error = state
            _check(db("ROLLBACK TO SAVEPOINT answer")[0] == "00000")
            result = []
        else:
            result = [line.split("|") for line in lines]
        _check(db("RELEASE SAVEPOINT answer")[0] == "00000")
    else:
        start = time.perf_counter_ns()
        try:
            result = db.execute(sql).fetchall()
        except Exception as exc:
            result = []
            error = type(exc).__name__
        elapsed = time.perf_counter_ns() - start
    # Keep every type. A serialized decimal is distinct from a string or float.
    cells = [[[type(cell).__name__, str(cell)] for cell in row] for row in result]
    return dict(sql=_sha(sql), rows=cells, error=error, ns=elapsed)


def run(file, engine, db, phase, items):
    if engine == "postgres":
        _check(db("SHOW server_version")[1][0].split()[0] == VERSIONS[engine])
    else:
        _check(db.execute("SELECT version()").fetchone()[0] == "v" + VERSIONS[engine])
    for d, s, rows, source, statements in items:
        _check(load_data(engine, db, d, rows, phase) == source)
        block = dict(
            engine=engine,
            version=VERSIONS[engine],
            phase=phase,
            domain=d,
            seed=s,
            source=source,
            answers={k: measure(engine, db, sql) for k, sql, _ in statements},
        )
        file.write(compact(block) + "\n")
        file.flush()
        if engine == "postgres":
            _check(db("ROLLBACK")[0] == "00000")
        else:
            db.execute("ROLLBACK")


def execute(output: Path, duckdb):
    items = registered()
    with output.open("x", encoding="utf-8", newline="\n") as file:
        for phase in PASSES:
            with postgres() as pg:
                run(file, "postgres", pg, phase, items)
            print("postgres", phase, flush=True)
            with closing(
                duckdb.connect(":memory:", config={"threads": 1, "enable_external_access": "false"})
            ) as conn:
                run(file, "duckdb", conn, phase, items)
            print("duckdb", phase, flush=True)
    print("Finished", _sha(output.read_text(encoding="utf-8")))
