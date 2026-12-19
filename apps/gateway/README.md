# Ontaix Gateway

Python 3.12 FastAPI service managed by uv. It is the one door for agents and applications: MCP for agents, A2A for tasks between agents, and an OAuth 2.1 resource server in front of both. This early build is the build of trial T-004 (`docs/trials/T-004-outside-agents.md`); it is not deployed.

## Layout

```text
app/
  main.py                 create_app(): mounts the doors; the run worker runs in its lifespan
  config.py               single pydantic-settings Settings class, env prefix ONTAIX_
  clients/                model_catalogue.py (read port onto the Live releases), secret_store.py
  models/                 auth/, catalogue/, agents/: one shape per file
  repositories/           registered clients, authorization codes, refresh tokens, refused callers
  routers/
    health.py             GET /healthz
    protected_resource.py GET /.well-known/oauth-protected-resource (RFC 9728)
    authorization_server.py  metadata (RFC 8414), /oauth/authorize, /oauth/token, /oauth/jwks
    agent_cards.py        GET /a2a/v1/agents/{agentId}/.well-known/agent-card.json and agent.json
  services/
    signing_key.py, token_service.py, authorization_service.py, bearer_guard.py
    tool_service.py       the read tools of contracts/mcp-tools.yaml, checked against the contract
    mcp_door.py           POST /mcp: streamable HTTP, no protocol session (2026-07-28, 2025-11-25)
    a2a_door.py           POST /a2a/v1/agents/{agentId}: A2A 1.0 JSON-RPC and the 0.3 wire format
    run_queue.py, ontaix_agent_runner.py   one task is one run, taken by the worker
    outbound_task_service.py               tasks to agents built elsewhere, approved cards only
  utilities/              resource_url.py, card_digest.py
tests/
  test_health.py
  t004/                   trial T-004: live gateway, outside agents, in-process trial catalogue
```

Without registered clients, a catalogue and agents, `create_app()` serves a gateway that refuses every caller, answers `unavailable` to every read tool and serves no A2A address.

## Client authentication in the local trial

By default the gateway advertises only client credentials in its OAuth metadata and A2A
cards. Registering a confidential client does not enable authorization codes. A valid request
to `/oauth/authorize` returns `access_denied` and the supplied state to the registered address.
An unknown client or an unregistered address gets no redirect. The token endpoint refuses
code exchange and refresh.

Only the Part A test server supplies an approval policy. It accepts its own platform client
on loopback after the gateway checks the registered redirect, PKCE, resource and scopes.
Each request needs a new decision. The trial refuses public clients and includes the issuer
in both success and error redirects. There is no environment or HTTP switch to enable this
test policy. Keep the trial on loopback. Browser sign-in and consent remain open for Part B.

See [server metadata](https://www.rfc-editor.org/rfc/rfc8414.html#section-2),
[authorization errors](https://www.rfc-editor.org/rfc/rfc6749.html#section-4.1.2.1)
and [issuer identification](https://www.rfc-editor.org/rfc/rfc9207.html#section-2),
checked 19 December 2026.

Use `client_secret_basic` or `client_secret_post` at the token endpoint. For Basic, form-encode
the identifier and secret separately before joining them with a colon. A space becomes `+`
and a literal plus becomes `%2B` ([RFC 6749, section 2.3.1](https://www.rfc-editor.org/rfc/rfc6749.html#section-2.3.1)).
The gateway decodes each component once.

## Resource and PKCE checks

Both endpoints accept a single gateway resource. An omitted or empty `resource` defaults to
the gateway. A malformed address, a fragment, credentials in the address, another audience
or repeated resource parameters produce `invalid_target`. A valid authorization request
with a bad target gets an error at the registered callback. The token endpoint returns HTTP
400 for an authenticated client. The gateway normalizes the scheme, host, default port and
trailing slash. The path and query remain case-sensitive.

The Part A client sends an unpadded base64url S256 challenge of 43 characters. At exchange,
the verifier must contain 43 to 128 ASCII letters, digits or characters from `-._~`, and its
digest must match the challenge. See [resource indicators](https://www.rfc-editor.org/rfc/rfc8707.html#section-2),
[request parameters](https://www.rfc-editor.org/rfc/rfc6749.html#section-3.1)
and [PKCE](https://www.rfc-editor.org/rfc/rfc7636.html#section-4.1), checked 19 December 2026.

## Client scopes in the local trial

Register each scope name in `RegisteredClient.allowed_scopes`. The default set is empty. A client
that omits `scope` on its first request gets no scopes. Names are case-sensitive and use the
[OAuth scope syntax](https://www.rfc-editor.org/rfc/rfc6749.html#section-3.3). The agent contract
still controls which tools the client may use and which agents may receive a task.

Both grants check the requested scopes against the registration. Code exchange and refresh also
check the earlier grant. A client can request a subset of that grant. A narrower access token on
refresh leaves the rotated refresh token's grant unchanged, so a later refresh without `scope`
uses the original grant ([RFC 6749, section 6](https://www.rfc-editor.org/rfc/rfc6749.html#section-6)).
The gateway checks the current registration again when it reads an access token.
If exchange or refresh returns `invalid_scope` or `invalid_target`, restart authorization.
That attempt has already consumed the one-use code or refresh token, including when a
request repeats the target. Retrying a spent refresh token can revoke the grant.

## Pending consent in the local trial

[The service tests](tests/t004/test_t004_consent.py) supply a controlled session and a rule for
one registered agent. A separate service instance uses these inputs. The application factory,
HTTP routes and default policy have no way to enable this experiment. No account role acquires
authority over a registered client.

`begin_consent` uses the ordinary authorization checks and requires the peer, listener,
gateway and registered callback to use `127.0.0.1`. The prompt identifies the person,
organization, client, agent, contract version, redirect address, resource and scopes.
The gateway keeps the original request, including the PKCE challenge and OAuth state.
The opaque decision handle is independent of that state.

`decide_consent` consumes the handle once, then checks the session, authority, registration
and deadline again. Only explicit approval can issue a code. Refusal returns
`access_denied` to the registered address. A stale or unknown request gets no redirect.
The ordinary code exchange and verifier checks still apply.

The single process holds up to 128 pending requests for 60 seconds each. It discards them
on restart. These measurements cover the service lifecycle only. Browser sign-in,
the policy that grants a person authority over an agent and the browser decision
remain open before use outside the trial.

### Recording one choice

The service requires an explicit Boolean and a server-supplied recorder. A prompt has a
fresh internal request ID independent of its handle, PKCE challenge and OAuth state.
Before returning an approval code or a refusal redirect, the service requires the
recorder to confirm a new committed entry for that ID. A malformed choice, a duplicate ID,
an error or a lost confirmation consumes the handle and returns no redirect. Start a
new request. The service checks the session, authority, registration, resource and
deadline again after the write. A recorded choice cannot issue a grant on its own.

The [record](app/models/auth/consent_decision.py) holds the request ID, UTC time,
decision and identifiers for the person, organization, client, agent, contract version
and scopes. It excludes URLs, state, session and handle values, PKCE material and
credentials. The [test recorder](tests/t004/consent_journal.py) uses a temporary SQLite
file and a new connection per operation. The test journal can read the decision
after the service is rebuilt. Pending requests, codes and grants stay in memory. The default
gateway has no consent writer or browser flow. A shared production audit log with
organization chains and retention is still required (FR-AUD-01 to FR-AUD-03).

## Authorization inputs in the local trial

The trial accepts a single value for each supported authorization and token field.
Duplicate values, including identical repetitions, get `invalid_request` without a
redirect. The same applies to a file in a supported text field. Unknown extensions
are ignored. The separate check for multiple `resource` values returns `invalid_target`
because the trial serves only one resource.

Use one client authentication method. Basic may include the same client ID in the
form. A different ID, a form secret alongside Basic or two authorization headers
make the request ambiguous. An unsupported authorization header cannot fall back
to form authentication. These checks precede any code exchange or refresh rotation.

The registered callback may already have a query. Its query cannot supply `code`,
`state`, `iss`, `error`, `error_uri` or `error_description`, even with an empty value
or an encoded name. A callback with a fragment is also refused. Both consent and the
Part A fixture apply this check before returning a code or an error to the callback.

See [RFC 6749 on client authentication](https://www.rfc-editor.org/rfc/rfc6749.html#section-2.3),
[authorization](https://www.rfc-editor.org/rfc/rfc6749.html#section-3.1)
and [token requests](https://www.rfc-editor.org/rfc/rfc6749.html#section-3.2),
and [RFC 8707 on resource indicators](https://www.rfc-editor.org/rfc/rfc8707.html#section-2),
checked on 19 December 2026.

## One-use authorization codes

The Part A gateway keeps the pending approval in process memory, indexed by a digest of
the code. The authenticated client named in that approval can consume it once. Another
authenticated code client receives `invalid_grant`. A client registered for client credentials
receives `unauthorized_client`. Both leave the approval available to its owner. An attempt by
the owner consumes the code even if the verifier or redirect address is wrong.

At the deadline the code is invalid. The next issue or exchange removes expired approvals,
including unused ones. A consumed code leaves only its digest and deadline in the expiry
queue until cleanup. Restarting the process discards all pending approvals. The default
gateway still denies code issuance.

## Refresh token reuse in the local trial

Each authorization code exchange starts a separate grant. A refresh token works once. If the
same authenticated client presents a spent refresh token again, the gateway refuses the request
and revokes every access and refresh token from that grant. Restart authorization to get a new grant.
Other grants, including a second grant for the same client, are independent.

Rotation keeps the original refresh deadline. The default is 24 hours from code exchange
(`refresh_token_ttl_seconds`). Access tokens have their own expiry. The gateway retains the
spent token digests long enough to detect reuse while any token from the grant can still be
used. This record lives in memory in one process. A deployment with multiple workers needs a
shared store that checks and rotates tokens atomically.

See [OAuth Security Best Current Practice, section 4.14.2](https://www.rfc-editor.org/rfc/rfc9700.html#section-4.14.2).

The other [trial safeguards](../../docs/trials/T-004-outside-agents.md#before-part-b-or-any-deployment-with-registered-clients)
are still required before part B or deployment with registered clients.

## Returning tasks in the loopback trial

An independent client starts a task without a parent. For the local return experiment, link an
approved outside agent to one dedicated `callback_only` registered client by setting the agent's
`callback_client_id`. This client cannot start an independent task. The configured gateway URL, approved card
and linked receiver all use numeric loopback addresses. Bind the trial listener to loopback too.

Before sending a linked task, the gateway keeps the authenticated chain and tool permissions in
memory and adds an opaque `ontaixParent` identifier to the outgoing metadata. The returning client
must echo that identifier and the exact `ontaixChain`. The gateway checks both against its own
record. A return cannot add permissions, revisit an agent, or exceed the trial's depth of three.
The parent permits one return after the outside agent acknowledges a pending task. An earlier
reply is refused without consuming the parent. A failed send, cancellation or observed terminal
result closes it. A failed status read also closes the parent, even if the remote task remains pending.

The local process allows 256 pending records and keeps each for up to 120 seconds. These are
trial settings. A restart loses the records, so late replies are refused. This experiment does
not establish which metadata Microsoft Copilot Studio will preserve. The shared A2A contract
has not changed.

## Conventions

Same as `apps/api`: absolute imports from `app.`, built-in generics, empty `__init__.py` files, module file order docstring, imports, logger, constants, public symbols, private helpers.

## Run Locally

```bash
uv sync
uv run uvicorn app.main:app --reload --port 8100
uv run pytest
uv run ruff check
```
