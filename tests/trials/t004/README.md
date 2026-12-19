# T-004 consent with a test member

This local experiment uses the API's HTTPS test client, a migrated PostgreSQL database
and the gateway's consent and token services. It opens no HTTP listener. It needs no
external account, provider key or public address.

## Run

Use the default project environments with Python 3.12. Leave
`ONTAIX_TEST_DATABASE_URL` unset to use a temporary PostgreSQL server. If set, it
must point to a dedicated disposable test database. From the repository root run

```text
cd apps/gateway
uv sync --frozen
cd ../api
uv sync --frozen
uv run --frozen python -m pytest -q -p tests.conftest -c pyproject.toml ../../tests/trials/t004
```

This separate command loads the API fixtures explicitly. The gateway runs in a child
process using its own `.venv` because both packages define `app` and `tests`.
The child asks for a fresh lookup when a request opens and on each side of the
decision write. The API resolves the actual session cookie under its application
database role and compares the test client's CSRF value. Only the person, organization
and session identifiers or an empty result travel back on the pipe. Sign-in credentials
stay with the API client. Grant credentials stay with the gateway.

## What this proves

A test permission names one member, organization, registration, agent, contract version,
resource and scope. Even this member must finish the password change and choose an
organization when needed. A decision belongs to the original session. Losing the session
or the permission before the decision leaves the temporary decision file empty.
An approval allows one code exchange with PKCE. The test verifies the resulting access
token and tries the code again. A refusal returns no code. Neither decision can be replayed.

No product role gains authority. The experiment has no consent page, HTTP consent
endpoint, browser origin check, shared audit writer or Copilot Studio connection.
The [trial report](../../../docs/trials/T-004-outside-agents.md#consent-with-a-test-member)
keeps the separate Part B requirements.
