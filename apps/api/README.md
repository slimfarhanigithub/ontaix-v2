# Ontaix API

Python 3.12 FastAPI modular monolith managed by uv. It is the only process that writes to the ontology store; every write is a proposal that a human approves or rejects.

## Layout

```text
alembic.ini              Alembic configuration; the URL comes from ONTAIX_DATABASE_URL
app/
  main.py                FastAPI entry point: routers under /api/v1, Problem+JSON handlers
  config.py              single pydantic-settings Settings class, env prefix ONTAIX_
  auth.py                caller resolution (session cookie, dev header), CSRF, organization binding
  admin.py               `python -m app.admin`: create the super admin, set a password (getpass)
  clients/db_client.py   async SQLAlchemy engines over psycopg 3, one per database role
  data/                  the hashed list of common breached passwords the password policy checks
  migrations/            Alembic env, runner and versions; 0001 executes contracts/schema.sql
  models/api/            Pydantic DTOs, camelCase on the wire, one file per shape
  models/storage/        SQLAlchemy mappings, one file per table
  repositories/          DB access, one module per table; the only users of the session
  services/              orchestration: proposals, decisions, scene, workspaces, ontologies
  utilities/             pure helpers: permissions, layout maths, listing, problems
tests/                   pytest against a real PostgreSQL (embedded pgserver or CI service)
```

## Conventions

- Absolute imports from `app.` only; ruff bans relative imports.
- Built-in generics (`list[str]`, `str | None`), never `typing.List` or `Optional`.
- Module file order: docstring, imports, logger, constants, public symbols, private helpers.
- `__init__.py` files stay empty.

## Run Locally

```bash
uv sync
uv run alembic upgrade head          # migrate; the product starts empty, nothing is seeded
uv run uvicorn app.main:app --reload --port 8000
uv run pytest
uv run ruff check
```

`ONTAIX_DATABASE_URL` must point at a PostgreSQL 16 database. Its login must be a member of the NOLOGIN roles `ontaix_app` (organization requests, confined by row-level security to one organization per transaction) and `ontaix_platform` (sign-in, the platform portal, cross-organization jobs), or give the platform login in `ONTAIX_PLATFORM_DATABASE_URL`; the migration creates both roles. A superuser login (the embedded test server, the compose stack) can `SET ROLE` to them as it is. Any other login is granted its role once, with the schema owner's login in `ONTAIX_DATABASE_URL` and the login names in `ONTAIX_APP_DATABASE_LOGIN` and `ONTAIX_PLATFORM_DATABASE_LOGIN` (default the same): `uv run python -m app.admin grant-database-roles`, safe to repeat. A deployment gives the API a login of its own: with the schema owner's login in `ONTAIX_DATABASE_URL` and the API's URL in `ONTAIX_API_DATABASE_URL`, `uv run python -m app.admin ensure-api-login` creates that login with the URL's password (or sets the password), grants it both roles and nothing else, and is safe to repeat.

Users sign in with an email and a password at `POST /api/v1/auth/sign-in`, which sets the `__Host-ontaix_session` cookie. There is no sign-up: the only default account is the super admin, created once by the owner in a terminal with the schema owner's login in `ONTAIX_DATABASE_URL` (only that login may grant the platform role):

```bash
uv run python -m app.admin create-super-admin <email>   # prompts twice, no echo
uv run python -m app.admin set-password <email>         # the super admin's own recovery
```

The super admin then creates organizations and their accounts from the platform portal. Only with `ONTAIX_ENVIRONMENT` `dev` or `test` and `ONTAIX_DEV_IDENTITY_HEADER=true` does the header `X-Ontaix-User: <email>` identify a user of issuer `dev` instead, which only a test creates (it has no password); `pnpm dev:stack` and the tests turn it on. On Windows the async driver needs a selector event loop: run uvicorn with `--loop asyncio` after setting `asyncio.WindowsSelectorEventLoopPolicy`, as `scripts/dev-stack.mjs` does.

Browser requests must identify a single session. Under [L-123](../../docs/07-decisions-and-assumptions.md), a second `__Host-ontaix_session` cookie causes a 401 on a protected route or a 403 at sign-in and sign-out, even if the tokens match. The API checks every [ASGI Cookie field](https://asgi.readthedocs.io/en/latest/specs/www.html) before resolving the user. [RFC 6265](https://datatracker.ietf.org/doc/html/rfc6265#section-4.2.2) advises against relying on cookie order.

Sign-in requires exactly one allowed `Origin`. Writes authenticated by a session also require exactly one matching `X-CSRF-Token`. Sign-out without a live session still clears the cookie with a 204.

## Tests

Tests use a real PostgreSQL. With `ONTAIX_TEST_DATABASE_URL` set (CI: the `postgres:16` service) they run there; otherwise the `pgserver` package starts an embedded PostgreSQL 16 in a temporary directory for the session. Each test module works in its own tenant.
