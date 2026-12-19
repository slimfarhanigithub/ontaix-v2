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

## Decision requests

Six additional cases send a POST through HTTPX to an in-process [ASGI test
application](decision_post.py). Each application holds a single pending request in
its own worker. The test client builds the request from its signed-in cookie jar.
The application requires one session cookie, a matching prompt identifier and a JSON boolean. It calls
the API's `require_csrf` with the request headers and the live session's token.
A failed check leaves the choice available to the original session. The gateway
checks that session again before and after the write.

The ASGI application serializes messages on its single pipe. Opposing POSTs get
one acknowledgment and one refusal to replay. The successful response has no
body or redirect. The worker verifies the grant or refusal internally.

This test application exists only inside the test process. No product route was
added. The checks exercise HTTP request handling with supplied Origin headers.
Browser behavior, the consent page, product authority, shared audit storage and
the external platform still need verification. No product role gains authority.
The [trial report](../../../docs/trials/T-004-outside-agents.md#consent-with-a-test-member)
keeps the separate Part B requirements.
