# Local Stack

Two Compose files, started from the repository root after copying `.env.example` to `.env` in this folder and setting its values:

| File | Starts | Command |
|---|---|---|
| `compose.yaml` | PostgreSQL, the API, the gateway, the Studio and the data sources of the reference data | `docker compose -f deploy/compose/compose.yaml up --build` |
| `reference-data.yaml` | The data sources alone, generated and loaded | `docker compose -f deploy/compose/reference-data.yaml run --rm --build refdata-load` |

## One Project per Worktree

`ONTAIX_COMPOSE_PROJECT` in `.env` names the Compose project, and with it every container (`<project>-<service>-1`) and volume (`<project>_<volume>`). It has no default: each worktree sets its own, for example `ontaix-` followed by the worktree folder's name, so one worktree's `up`, `down` or load never touches another's stack. Without it, Compose stops with the message that asks for it.

Two stacks that run at the same time also need different host ports. The data sources take theirs from `REFDATA_PG_HOST_PORT`, `REFDATA_MSSQL_HOST_PORT` and `REFDATA_MYSQL_HOST_PORT`; the rest of `compose.yaml` uses fixed ports (5432, 8000, 8100, 5173), so only one full local stack runs at a time.

The stack started before this setting existed runs under the project name `ontaix`: setting `ONTAIX_COMPOSE_PROJECT=ontaix` keeps using its containers and loaded data. `tests/reference-data/README.md` describes the data sources.
