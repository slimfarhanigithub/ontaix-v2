# Trial T-004: Agents Built Outside Ontaix, Over MCP and A2A

Question (trial T-004, D-175, D-185): do two agents built outside Ontaix connect to an early build of the gateway over MCP, each under its grant (client credentials; authorization code with PKCE)? Does a task pass over A2A in both directions? The answer fixes the shape of `contracts/mcp-tools.yaml` and `contracts/a2a.yaml`, the wire formats accepted and the public card (A-053).

Status on 2026-12-17: **part A measured** (an outside agent in an open-source framework, and the client path of a platform). **Part B waits for the owner** (Microsoft Copilot Studio, see below). Only what a test proved is reported here (D-093).

## Summary

| Point | Result | Test (`apps/gateway/tests/t004/`) |
|---|---|---|
| The gateway is a resource server: 401 with a pointer to its Protected Resource Metadata (RFC 9728) | Measured: yes | `test_t004_mcp_client_credentials.py::test_t004_discovery_from_the_401_challenge` |
| No dynamic client registration (D-174) | Measured: the issuer metadata names no registration endpoint | same test |
| Client credentials grant, 15-minute token for the gateway, carrying organization, agent, contract version | Measured: yes | `::test_t004_client_credentials_token_is_short_lived_for_the_gateway` |
| An unregistered client is refused and listed (FR-AGT-12) | Measured: `invalid_client`, 401, listed | `::test_t004_unregistered_client_is_refused_and_listed` |
| A wrong secret is refused | Measured: yes | `::test_t004_wrong_secret_is_refused` |
| No token is issued for another resource (RFC 8707) | Measured: `invalid_target` | `::test_t004_token_for_another_resource_is_not_issued` |
| A token whose audience is not the gateway is refused | Measured: 401 `invalid_token`; the same token for the gateway passes | `::test_t004_token_with_another_audience_is_refused_by_the_gateway` |
| A tampered token is refused | Measured: yes | `::test_t004_tampered_token_is_refused` |
| MCP revision 2026-07-28: `server/discover`, no protocol session | Measured: 200, no `Mcp-Session-Id` | `::test_t004_server_discover_on_revision_2026_07_28` |
| Outside agent in Pydantic AI lists the tools and calls a read tool | Measured: 3 tools, `search_concepts` answered | `::test_t004_framework_agent_lists_tools_and_calls_a_read_tool` |
| Official MCP SDK client negotiates 2026-07-28 and reads | Measured: `get_concept`, `list_metrics` | `::test_t004_sdk_client_negotiates_2026_07_28_and_reads` |
| A client on revision 2025-11-25 is accepted | Measured: initialize handshake, list and call | `::test_t004_client_on_revision_2025_11_25_is_accepted` |
| Input outside the tool's schema is refused | Measured: refusal `not_allowed` | `::test_t004_input_outside_the_schema_is_refused` |
| Served tool definitions equal the contract | Measured: title, description, input schema equal for the 3 tools | `::test_t004_served_tool_definitions_match_the_contract` |
| No secret or token reaches the log | Measured: yes, at DEBUG | `::test_t004_no_secret_or_token_reaches_the_log` |
| Authorization code with PKCE, client registered by hand, through the SDK's OAuth client | Measured SDK code exchange, list and call with test approval on loopback | `test_t004_mcp_authorization_code.py::test_t004_sdk_client_signs_in_with_code_and_pkce_and_reads` |
| A tool the contract does not allow is absent and refused | Measured: absent from the list; `not_in_contract` | same test |
| PKCE: wrong verifier, missing challenge; code used once; refresh token rotates; unregistered redirect gets no redirect; each client uses only its grant | Measured: all refused as expected | `test_t004_mcp_authorization_code.py`, six tests |
| Card without a token: name, purpose, version, address, authentication; no skills (A-053) | Measured; the SDK parses it | `test_t004_a2a_inbound.py::test_t004_card_without_a_token_has_no_skills` |
| Card with a token: the skills | Measured | `::test_t004_card_with_a_token_has_the_skills` |
| Card at the earlier path | Measured: `/.well-known/agent.json`, same document, with the 0.3 fields | `::test_t004_card_at_the_earlier_path_carries_the_earlier_fields` |
| No list of agents without a token | Measured: 404 | `::test_t004_no_list_of_agents_and_no_card_for_an_unknown_address` |
| A task without a token is refused | Measured: 401 | `::test_t004_task_without_a_token_is_refused` |
| Inward: SendMessage and GetTask over A2A 1.0 | Measured: completed, read again | `::test_t004_send_and_get_over_a2a_1_0` |
| Inward: CancelTask | Measured: a task waiting for the worker is cancelled; its run never runs | `::test_t004_cancel_a_task_that_waits_for_the_worker` |
| Earlier wire format: `message/send`, `tasks/get`, version header empty or `0.3`, lower-case states | Measured | `::test_t004_earlier_wire_format_without_version_header`, `::test_t004_earlier_wire_format_with_version_0_3` |
| Guards: receiver not named, chain, effective access (D-177, D-179, D-184) | Measured: rejected, rejected, failed with `not_in_contract` | three tests of `test_t004_a2a_inbound.py` |
| Outward: the gateway sends a task, reads it again, cancels one | Measured: completed; input-required then cancelled | `test_t004_a2a_outbound.py`, two tests |
| Outward guards: receiver not named, changed card held, credentials not set | Measured: no task leaves | `test_t004_a2a_outbound.py`, three tests |
| A task stays private to the client that sent it: another client's `GetTask`, `CancelTask`, `ListTasks`, `tasks/get`, `tasks/cancel` | Measured: "task not found" (-32001) for each read and cancel; the other client's list holds only its own tasks; the owner's task untouched. The test fails when the task store is shared between clients (checked once by making it shared) | `test_t004_a2a_task_privacy.py::test_t004_another_client_cannot_read_cancel_or_list_a_task` |

## How It Was Run

- Command: `uv run pytest tests` in `apps/gateway`, with `uv run ruff check` and `uv run ruff format --check`, both clean.
- Runs: three consecutive local runs on 2026-12-17, the first at 22:55 UTC, on Windows 11 with Python 3.12: 41 passed each time (40 trial tests and the health test), in 11.8 s, 14.1 s and 51.6 s (the last after a dependency re-sync). These are local runs on the development workstation; no CI run exists yet, because the branch is not pushed.
- The gateway and the outside agent each run under uvicorn on a free loopback port for the test session. Client secrets are generated when the session starts and registered as SHA-256 digests; the gateway generates its ECDSA P-256 signing key in memory at start. Nothing secret is written to disk.
- Versions, read from the project virtual environment: `mcp` 2.3.0, `a2a-sdk` 1.4.1, `pydantic-ai-slim` 2.82.0 (with `fastmcp-slim` 4.2.5 as its MCP client), `pyjwt` 2.15.1, `cryptography` 51.0.1, `fastapi` 0.141.1, `uvicorn` 0.54.0.
- No language model takes part. Both outside agents run Pydantic AI with a scripted `FunctionModel`; the trial tests the connection, the sign-in, the tools and the tasks, which need none.

```mermaid
flowchart LR
  subgraph Outside["Built outside Ontaix (tests/t004)"]
    FA["Framework agent<br/>Pydantic AI, client credentials"]
    PC["Platform client path<br/>MCP SDK OAuth, code + PKCE"]
    OA["Outside A2A agent<br/>A2A SDK + Pydantic AI, API key"]
  end
  subgraph Gateway["Early gateway (apps/gateway)"]
    AS["Authorization server<br/>/oauth"]
    PRM["Protected Resource Metadata"]
    MCP["MCP door /mcp<br/>2026-07-28, 2025-11-25"]
    A2A["A2A door<br/>/a2a/v1/agents/{id}"]
    RUN["Run queue and worker"]
    OUT["Outbound tasks"]
    CAT["Trial catalogue<br/>in-process, tests only"]
  end
  FA -->|discover, token| PRM
  FA -->|client credentials| AS
  PC -->|code + PKCE| AS
  FA -->|tools| MCP
  PC -->|tools| MCP
  FA -->|SendMessage, GetTask, CancelTask| A2A
  MCP --> CAT
  A2A --> RUN --> CAT
  OUT -->|SendMessage, GetTask, CancelTask, API key| OA
```

## What the Early Gateway Holds

- An authorization server of its own at `{gateway}/oauth`: metadata (RFC 8414) at `/.well-known/oauth-authorization-server/oauth`, `/oauth/authorize`, `/oauth/token`, `/oauth/jwks`. Client credentials work by default. Only the Part A test server also offers authorization code with PKCE (S256 only) and refresh tokens that rotate on each use. Neither server offers a registration endpoint. Tokens are ES256 JWTs, 900 seconds, audience the gateway's canonical address. The authorization response carries the issuer (RFC 9207). The MCP SDK's own token handler does not implement the client credentials grant (`mcp/server/auth/handlers/token.py` in `mcp` 2.3.0, read 2026-12-17), so the endpoints are the gateway's own.
- A resource server check in front of both doors, built from the MCP SDK's bearer middleware with the gateway's own token check (signature, algorithm, issuer, audience, expiry, client still registered).
- The MCP door: the SDK's stateless session manager answering JSON, three read tools of `contracts/mcp-tools.yaml` (`search_concepts`, `get_concept`, `list_metrics`) checked against the caller's contract and the input schema on every call.
- The A2A door of one agent of Ontaix ("Concept finder"): the A2A SDK's JSON-RPC handler with its 0.3 compatibility on the same address, an executor that turns one task into one queued run, and the card at both well-known paths.
- Outbound tasks: the approved card of the outside agent is stored as a digest of its address, skills and authentication; the card is read again before each task; the credential comes from a secret store.
- The read tools answer from an in-process trial catalogue (`tests/t004/trial_catalogue.py`): three generic concepts and one metric written for the trial, no client data, imported by the tests only. `create_app()` without it answers every read with the refusal `unavailable`.

## Facts Observed About the Protocols

Each fact was observed on 2026-12-17 against the versions above, in the test named.

- MCP 2026-07-28 (`mcp` 2.3.0): a request without a session must carry the headers `MCP-Protocol-Version` and `Mcp-Method`, and `params._meta` must hold `io.modelcontextprotocol/protocolVersion` and `io.modelcontextprotocol/clientCapabilities`; without them the server answers 400 with JSON-RPC errors -32602 or -32020 (`test_t004_server_discover_on_revision_2026_07_28`). The SDK client in its default mode probes `server/discover` and adopts 2026-07-28; in legacy mode it runs the 2025-11-25 handshake against the same stateless address (two SDK tests).
- MCP authorization (`mcp` 2.3.0 OAuth client): it reads the Protected Resource Metadata, accepts a resource that is a parent of the MCP address, sends it as `resource` without a trailing slash, and uses a client registered by hand without any registration call (`test_t004_sdk_client_signs_in_with_code_and_pkce_and_reads`).
- A2A (`a2a-sdk` 1.4.1, specification 1.0.0 as cited in `contracts/a2a.yaml`): an empty `A2A-Version` header reads as 0.3, so `SendMessage` without the header is refused while `message/send` is served (`test_t004_current_method_names_need_the_version_header`, `test_t004_earlier_wire_format_without_version_header`).
- A2A card: when the card lists a 0.3 interface, the SDK serves one document with the 1.0 fields and the 0.3 fields `url`, `preferredTransport` and `protocolVersion` merged (`test_t004_card_at_the_earlier_path_carries_the_earlier_fields`). The card format requires a non-empty scope map in an OAuth flow; the SDK warns when it is empty. A card with `skills: []` parses in the SDK.
- A2A tasks: `configuration.returnImmediately` returns the task at `TASK_STATE_SUBMITTED`; `SendStreamingMessage` is refused when the card says streaming is false; a task in `TASK_STATE_INPUT_REQUIRED` can be cancelled (`test_t004_cancel_a_task_that_waits_for_the_worker`, `test_t004_streaming_is_refused`, `test_t004_gateway_cancels_a_task_that_waits_for_input`).

## Limits of Part A

- The Part A server automatically approves only its own confidential platform client on loopback. The SDK exercises the protocol without a person signing in. The default gateway offers client credentials only, even when a client has a registered redirect and PKCE.
- Both A2A sides use the same SDK (`a2a-sdk` 1.4.1); the two MCP clients are independent (the MCP SDK's and FastMCP's). Part B is the check against an implementation that is not ours.
- Outbound sign-in is tested with an API key in a header only. OAuth 2.0 client credentials and authorization code with a stored refresh token (D-183) are not built.
- Built: mode Automatic only. Not built: Requires approval for a task, tasks per day, rate, budget, metering, pause, audit, the `send_task` tool, the trace of a run, tools `ask` and `request_action` (D-175 asks for one call of each type; those tools are waves 4 and 5).
- Stores and the run worker are in process memory; the signing key does not rotate.
- The run started by a task uses the sender's token with the common part of the two contracts' tools; how a native agent's run gets its own token is still the open point of ADR 0012.
- The gateway listened on loopback only; nothing was deployed.

## Before Part B or Any Deployment With Registered Clients

The security review of the trial build (pull request 177) asks for these before part B runs, or before any deployment holds registered clients:

- A person's sign-in, authority to act for the agent and consent to the individual request at `/oauth/authorize` are still required before Part B. As of 19 December 2026, [the default gateway denies code issuance](../../apps/gateway/README.md#client-authentication-in-the-local-trial). The Part A fixture alone supplies automatic approval. The tests cover denial, request validation, discovery and both paths to the agent card in `test_t004_authorization_boundary.py` and `test_t004_card_grants.py`.
- On 19 December 2026 the local [one-use code checks](../../apps/gateway/README.md#one-use-authorization-codes) verified client binding, concurrent exchange and expiry. The gateway drops unused expired approvals on its next code operation.
- Implemented locally on 19 December 2026. [Refresh token reuse](../../apps/gateway/README.md#refresh-token-reuse-in-the-local-trial) revokes all access and refresh tokens from the affected grant in the trial process.
- Implemented locally on 19 December 2026 after part A. Both grants, code exchange, refresh and access token verification check [registered scopes](../../apps/gateway/README.md#client-scopes-in-the-local-trial).
- A [local return experiment](../../apps/gateway/README.md#returning-tasks-in-the-loopback-trial) binds one reply to its recorded chain and dedicated client. The callback identity, parent identifier and one-return rule are provisional. Part B must verify what the external platform preserves. The experiment is confined to loopback and one process.
- Implemented locally on 19 December 2026. Basic client authentication decodes both form-encoded components with `unquote_plus` (RFC 6749 section 2.3.1).

On 19 December 2026 the [input checks](../../apps/gateway/README.md#authorization-inputs-in-the-local-trial)
refused repeated fields and competing client authentication on the local gateway.
After a duplicate code field or a file in either position of a resource pair, a clean retry
redeemed the code. A duplicate refresh token also permitted a clean retry. Repeated text
resources follow the separate `invalid_target` rule and do not have this retry guarantee.
The callback checks rejected prefilled response fields and retained unrelated query values.
The tests in `test_t004_authorization_inputs.py` and `test_t004_consent.py` ran locally.

### Pending consent on loopback

On 19 December 2026 a [local service experiment](../../apps/gateway/README.md#pending-consent-in-the-local-trial)
used controlled session and authority inputs. A single approval produced a code that the
registered client exchanged using its verifier. The access token matched the approved
organization, agent and scopes. The tests also exercised refusal, replay, concurrent
decisions, expiry and changes to the session, registration and authority. The loopback
restriction includes the registered redirect. The default HTTP service remains closed to
code issuance. No human sign-in, browser consent or external platform was tested here.

### Recording the local decision

On 19 December 2026 the [local consent tests](../../apps/gateway/tests/t004/test_t004_consent.py)
recorded approvals and refusals in a temporary SQLite file. A separate connection
observed the approval before code issuance. Rebuilding the service left the entry
readable and the handle unusable. Opposing decisions racing on one handle produced
one entry and one matching response. The service refused a second entry with the
same ID. A blocked insert or a lost confirmation gave no redirect, including when
the entry had already committed. Loss of authority during the write prevented a code.

This verifies the [local order of operations](../../apps/gateway/README.md#recording-one-choice)
with controlled identities. A recorded decision alone cannot restore access. The
production audit path, real sign-in, authorization policy and browser decision are open.

### Consent with a test member

On 19 December 2026 all 12 [local session cases](../../tests/trials/t004/README.md)
passed on Windows. The API signed synthetic members in through its HTTPS test client
and resolved their cookies against PostgreSQL. A separate local process ran the gateway
with one explicit test permission. An approval yielded a code that worked once with
PKCE. The access token matched the reviewed client, organization, agent, contract version,
resource and read scope. A refusal returned no code. Each left one decision in the
temporary file.

The trial refused to transfer a pending decision to another session or organization.
It also blocked a signed-out cookie, idle and absolute expiry, disabled membership,
missing or incorrect CSRF values and revoked permission. Neither a different signed-in
member nor a second registration for the same agent nor a broader registered scope
satisfied the permission.

These are service checks with test identities. Browser consent, origin checks on a real
consent route, the product authority rule and shared audit storage remain open. No
external sign-in occurred. The default gateway still offers client credentials only.

### Decision requests in the local trial

On 19 December 2026 all 18 session cases passed on Windows. The six [additional
cases](../../tests/trials/t004/README.md#decision-requests) used an in-process HTTP
application with one pending choice. The application checked the signed-in member's
cookie against PostgreSQL and used the API's Origin and CSRF checks. Invalid requests,
a repeated session cookie and a second session could not consume the choice. The original session could still
approve or refuse once. A request prepared before sign-out or membership disablement
could no longer decide. Two opposing POSTs yielded one acknowledgment and one matching
record in the temporary journal.

The test client supplied the headers. The test application serialized access to a
single gateway worker and opened no listening port. No browser, deployed consent route,
shared audit log or outside platform took part. No role received consent authority.

## Part B: Microsoft Copilot Studio

On 19 December 2026 the owner authorized this external trial, including
a short-lived HTTPS endpoint for the trial. A read-only
[environment listing](https://learn.microsoft.com/en-us/rest/api/power-platform/environmentmanagement/environments/list-environments-for-user)
at 23:41 Paris returned zero environments and no next page for the signed-in
identity. This only describes that identity's access. No endpoint was published.

Before opening a route, verify a signed-in member's authority and per-request
consent, durable audit recording, callback registration, and narrow ingress
and egress. Keep the Part A fixture on loopback. Microsoft's
[MCP configuration](https://learn.microsoft.com/en-us/microsoft-copilot-studio/mcp-add-existing-server-to-agent)
and [A2A setup](https://learn.microsoft.com/en-us/microsoft-copilot-studio/add-agent-agent-to-agent)
guide the trial. They cannot establish interoperability with this gateway.
The [reverse direction](https://learn.microsoft.com/en-us/microsoft-copilot-studio/agents-experience/publication-channels-mcp-agent-to-agent)
also needs the platform's identity and endpoint configuration.

Part B settles what only the real platform can: whether Copilot Studio reads our public card without a token (A-053), which A2A wire format it sends, whether its preview accepts our sign-in, and whether its MCP wizard connects with a client registered by hand under the authorization code grant (D-174, D-185).

The live trial still requires two things.

1. A Copilot Studio environment in his tenant where an agent may be created (its name is enough).
2. His own sign-in to that environment in his browser, at the time of the run.

The team then registers the Copilot Studio client with the redirect address the wizard shows (an address is not a secret); the client secret is generated into the secret store and the owner pastes it into the wizard from there.

## Proposed Changes to `contracts/mcp-tools.yaml`

For the Architect, who applies them with a line in `docs/07`.

1. `protocol.mcp`: record the request headers of 2026-07-28 (`MCP-Protocol-Version`, `Mcp-Method`) and the two required `_meta` keys; record that the gateway answers JSON, not a stream.
2. `authorization`: name the addresses (Protected Resource Metadata at `/.well-known/oauth-protected-resource`, also under `/mcp`; issuer `{gateway}/oauth`; its metadata, authorize, token and JWKS addresses), PKCE S256 only, the issuer in the authorization response (RFC 9207), one-use rotating refresh tokens, client authentication `client_secret_basic`, `client_secret_post` or `none` for a public client with PKCE, signature ES256, `invalid_target` for a resource other than the gateway, and the token claims `iss`, `sub` (agent), `aud` (canonical gateway address, no trailing slash), `client_id`, `org`, `agent`, `contract_version`, `scope`, `jti`.
3. `refusals`: fix the shape of a refused call: a tool result with `isError: true` and `structuredContent: {reason, message}`; add a reason for input that does not match the schema (the trial uses `not_allowed`; a distinct `invalid_input` reads better).
4. `tools`: add an `outputSchema` to each read tool; the trial's outputs are `{concepts: [{id, label, definition, release}]}`, `{concept: {id, label, definition, properties, release}}` and `{metrics: [{id, label, conceptId, release}]}`.
5. State that `format: uuid` is enforced.

## Proposed Changes to `contracts/a2a.yaml`

1. `wireFormats.earlier.cardPath`: `/.well-known/agent.json`, serving the same document as the current path, with the 0.3 fields merged in; to be confirmed against Copilot Studio in part B.
2. `wireFormats.earlier`: record that the current method names with an empty version header are refused, since empty reads as 0.3.
3. `agentCard.shapes.withoutToken`: `skills` present and empty rather than absent, so that SDK parsers accept the public card; the authentication lists two OAuth 2.0 schemes (`ontaixGateway`, client credentials; `ontaixGatewayCode`, authorization code with PKCE), each with `oauth2MetadataUrl` and a one-entry scope map, which the card format requires.
4. `guards`: the chain travels in the message metadata key `ontaixChain` (agent identifiers); the receiver appends the sender; a chain of more than three, or one that holds the receiver, is refused.
5. Refusals of a task: `TASK_STATE_REJECTED` with the reason and a sentence in the status message; a run whose effective access refuses a tool ends `TASK_STATE_FAILED` with that reason. A structured data part `{reason, message}` would be easier for a machine than the text prefix the trial uses.
6. `authentication.outbound`: add the two reasons a task does not leave: the card changed (held until the Owner accepts it) and credentials not set.
7. `operations.SendMessage`: honours `returnImmediately`; `SendStreamingMessage` is refused while the card says streaming is false.

## Decisions to Log

For the orchestrator, to log in `docs/07`:

- The early gateway's authorization server is its own code, not the MCP SDK's handler, because the SDK's server side has no client credentials grant (`mcp` 2.3.0).
- The gateway uses the official MCP Python SDK (MIT) and the A2A Python SDK (Apache-2.0); the outside agents use Pydantic AI (MIT).
- The A2A door serves one card document for both wire formats at both well-known paths.
- Trial runs need no language model: outside agents use scripted models.
- New runtime dependency `certifi` (MPL-2.0, through `httpx`, which the A2A SDK requires) is outside the licence list of `AGENTS.md` section 6 and needs a decision; `pywin32` (PSF) comes in on Windows only.

## Files

- Gateway: `apps/gateway/app/` (see `apps/gateway/README.md`), `apps/gateway/pyproject.toml`, `apps/gateway/uv.lock`.
- Trial tests and outside agents: `apps/gateway/tests/t004/`.
