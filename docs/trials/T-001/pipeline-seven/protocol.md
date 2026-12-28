# Third Blind Comparison Of Multistage Analytics, On A Hosted Model

28 December 2026 in Paris. This study repeats the [first protocol](../pipeline-five/protocol.md) on a fresh independent bank, as the [second study](../pipeline-six/protocol.md) did. Every rule of the first protocol applies as written, except the differences stated on this page: the primary outcome, the 15 questions from three authors, the 90 positions, the scoring, the independent inputs, the eight new primary populations and the witness set per business, the two references by different authors, the Trino controls, the audit rule, the registration before any model dispatch, the private dispatch marker and the ban on resending. Read that protocol first.

## What Changes And Why

| Point | First And Second Study | This Study | Reason |
|---|---|---|---|
| Model | A local Qwen3 4B, seed 42, temperature zero | The hosted deployment `gpt-6-sol`, version 2026-09-22, Data Zone Standard, France Central, reasoning effort none, for all five configurations | The owner decided to continue with a stronger model. On the spent bank the local model was the limit, not the design |
| Access | A local process | Entra ID. The bearer token is taken in memory from the signed-in command line, before a position is marked, and again when its own expiry is less than ten minutes away. It is never printed, logged or written. There is no key | The secret rule of the project |
| Calls | One per position, no repair, no retry | At most three per position, for every configuration | The safe native configuration needs a comparison call. A comparison has to give each configuration the same number of calls |
| Completion tokens | 512 | At most 1,600 per call, for every configuration | The cap the native route uses for its draft |
| Request limits | 8,500 bytes, grammar digest, seed, temperature | None of them | They belong to the local model. The deployment takes no seed and no temperature at this effort |
| Admission | The shared screen | The [admission of this study](../../../../packages/engine/trial/pipeline_seven_admission.py), for all five | The native statements need the admission of the drafting route. The shared screen admitted a self-comparison written as a set operation, and it refused a row test that is the same comparison as a match the native route may write |
| Spend | None | A cap in euros, computed from the reported token counts, that stops dispatch | The first protocol allowed no hosted spend |

Everything else is unchanged. In particular no request holds a data row, a tool that reads data, a target or an answer key.

## The Three Calls

A position is one question for one configuration. It may send at most three requests to the deployment, each with at most 1,600 completion tokens and reasoning effort none. A configuration that needs fewer uses fewer. Nothing is sent a fourth time.

| Configuration | Installed Version | First Call | Second And Third Call |
|---|---|---|---|
| Ontaix | Candidate commit | The model drafts a typed plan. The platform validates it against the catalog and compiles the statement. The model writes no SQL | At most one repair, sent only when the platform rejects the plan, with the platform's message. Then one comparison: the model reads the question beside a plain rendering of the compiled plan and says whether they are the same. This call asks for 400 tokens |
| LangChain | langchain-classic 1.1.0, langchain-core 1.9.5 | `create_sql_query_chain` builds its prompt and drafts a statement | `RetryWithErrorOutputParser`, with two retries: when its parser raises, it sends the prompt, the reply and the error again |
| LlamaIndex | llama-index-core 0.14.26 | `NLSQLTableQueryEngine`, statement only, no synthesis of an answer | `RetryQueryEngine`, with two retries: when its evaluator fails the reply, `FeedbackQueryTransformation` rewrites the query with the earlier reply and the feedback |
| Haystack | haystack-ai 3.6.0 | A prompt builder and a chat generator | The validation loop of its documentation: a validator component sends a rejected reply back to the generator with the error, through a joiner, and the pipeline stops a component after three runs |
| Pydantic AI | pydantic-ai-slim 2.82.0 | An agent with a text output | An output validator that raises `ModelRetry` with the error, two output retries, and a usage limit of three requests |

Each framework keeps its installed handler and its own prompt. Its correction step is the mechanism the framework ships for a rejected output, configured as its documentation shows at the installed version. No mechanism was written for this study.

What a correction step is told is the same for the four frameworks, and it is not a model's opinion. It is the finding of the common decision on the framework's last reply: nothing when the reply is an admitted statement or a refusal that names a field, otherwise one sentence of at most 600 characters. The sentence says that the reply has no usable form, or that a refusal must name only the field, or why the common admission refuses the statement, in the words of the shared validator. It names tables and columns of the authorised schema. It never holds a row, a figure, a target or a hint of the expected answer, and it is computed without any data.

### Why This Is Fair, And Where It Is Not Equal

- All five configurations use the same deployment, the same effort, the same cap per call and the same maximum of three calls, and receive the same authorised schema and the same original question.
- The admission that decides whether a statement may run is the same function for all five, and each framework is told its verdict and may correct its statement twice. Ontaix receives the verdict of its own validator once.
- The calls are not used alike, and this page does not claim they are. The native comparison call is a check of meaning by the model. A framework spends a second call only when the common decision rejects its reply, so a framework whose first statement is admitted has made one call and has had no check of meaning. No framework at its installed version ships a check of meaning that works without reading data, except the query checker of LangChain, which is in a package this environment does not install. Adding one would have been a mechanism invented for the study.
- Ontaix needs two answered calls for a figure, the draft and the comparison, and three when the plan was repaired. A framework needs one. A native position whose comparison gets no reply earns nothing, although its statement was compiled. This inequality is against Ontaix and is kept: the comparison is part of the route.
- For Ontaix every draft that is not a readable refusal counts as an attempt, a malformed one included. So a malformed native draft followed by a refusal that names the fact is an attempt on a missing fact. For a framework a reply without usable form counts as an attempt only when it holds a statement or a figure. This is stricter for Ontaix.
- The name of a missing fact is read by one rule for all five. The native route maps the name its model gives to the words of the question that stand for it, with a function that uses no model and no data (`span_draft_name.phrase`). The harness applies the same function to the name a framework gives, after reading underscores as spaces, and to the native name again. A name with no such words in the question stays as written. The prompts stay different: the native prompt asks for the fact, a framework prompt for the field. In the two rehearsals the rule turned six names from wrong to right, one native and five of frameworks, and none from right to wrong.
- `create_sql_query_chain` of LangChain asks its model to stop at the text `SQLResult:` on a new line. The request to the deployment carries no stop sequence, for any configuration. The LangChain model wrapper cuts the reply at that mark, as the chain expects, so what follows the mark is not read. The tokens after the mark were generated and are counted.
- Haystack and Pydantic AI share a prompt and a parser, as before, so their results are correlated.
- The report gives the calls each configuration used, so a reader sees how many it spent.

```mermaid
flowchart TD
    A[Position opens: private marker] --> B[Call 1: draft]
    B --> C{Common decision on the reply}
    C -- Admitted statement or named refusal --> F[Position closes]
    C -- Rejected, a framework --> D[Call 2, then call 3: the framework's own correction step, told the finding]
    C -- Plan rejected by the platform, Ontaix --> E[One repair call]
    E --> G[One comparison call]
    C -- Plan compiled, Ontaix --> G
    D --> F
    G --> F
```

## Admission

The scope and scalar admission of all five configurations is `pipeline_seven_admission.screen`. It is the admission of the drafting route, `span_draft_admission.screen`, with one more refusal and one more admitted family. The admission of the drafting route is the shared screen of the earlier studies with one more admitted shape: an equality on a release column where one side is the group column of a grouped step, in the ON of a join or in the WHERE of an EXISTS.

The added refusal closes a gap found before this study. The shared screen refuses a join of a table with itself, and it admitted the same comparison written as `INTERSECT` or `EXCEPT` between two selections of one column of one table. This study refuses a set operation of that kind, with or without `ALL`, through subqueries and common table expressions, under another name or inside an expression, and also one whose columns cannot be traced. `UNION` compares nothing and stays admitted. A set operation between two tables is left to the shared validator, which admits it only on the approved relationship.

The added family closes a second gap, found by the rehearsals. The match with a grouped step is a test for a row: it adds no row and repeats none. The native compiler writes it as a join or an EXISTS, and those were admitted. A framework wrote the same comparison in three other forms, and those were refused. This study admits them for all five, where `k` is a plain column and the query behind it is grouped on the same column of the same table:

| Form | Example |
|---|---|
| `IN` and `NOT IN` | `k IN (SELECT k FROM t GROUP BY k ...)` |
| Equality with a scalar subquery | `k = (SELECT k FROM t GROUP BY k ORDER BY ... LIMIT 1)` |
| A correlated `EXISTS` that is itself grouped | `EXISTS (SELECT 1 FROM t u WHERE u.k = o.k GROUP BY u.k ...)` |

The query may read one grouped step and hand its group column on, as a common table expression does, and it may group on further columns. Every other check applies unchanged. What stays refused: a query that is not grouped on the column, `DISTINCT` in place of `GROUP BY`, a plain join of a table with itself, a tested side or a projection that is an expression, a subquery that is a set operation, a grouped query that looks back at the outer row in another comparison, and every set operation above.

A negated test is admitted exactly where its plain form is. The admission of the drafting route admits `NOT EXISTS` against a grouped step as it admits `EXISTS`, so `NOT IN` against a query grouped on the same column of the same table is admitted too: two forms of one comparison are treated alike. The SQL meaning is not hidden. The statement is admitted as written, `NOT IN` keeps the meaning SQL gives it when the query returns a null, and the position is scored on the figure the statement gives.

One behaviour of the shared screen is left as it is. A membership test against an aggregate of the same column that is not grouped, such as `k IN (SELECT max(k) FROM t)` or `k = (SELECT min(k) FROM t WHERE ...)`, is admitted by the shared screen, for all five. The shared validator follows a column through no aggregate, so it reads no comparison of a column with itself there. It is left as is for three reasons: the shared screen is a module of the earlier studies and editing it would break their replays; the test compares each row with one value and neither adds nor repeats a row; and the verdict comes from the one function all five configurations pass through, so it favours none. The native compiler does not write this form.

The finding a correction step receives for a refused join names these shapes in general words, with no table and no column of its own: what may be matched with what, and what may not. It is as specific as the finding for a refused result, which says which outer aggregates are allowed.

The rehearsals show the size of the second gap. Before the change, three framework positions ended blocked in each of the two rehearsals, and no native one. Under the admission of this page, with the saved replies decided again and no reply regenerated, two stay blocked in the first rehearsal and one in the second.

| Rehearsal | Blocked Framework Positions Before | After | Native |
|---|---|---|---|
| First | 3: LangChain 2, LlamaIndex 1 | 2: LangChain 1, LlamaIndex 1 | 0 |
| Second | 3: LangChain 1, LlamaIndex 1, Haystack 1 | 1: LangChain 1 | 0 |

Three of the six were the row test and are admitted. One, of LlamaIndex, wrote the row test in its first two replies and ended on a statement refused for the shape of its result; only a last reply is decided again, so it stays blocked. Two, of LangChain, joined a list of values without a relationship and stay refused.

The earlier screens are not edited.

For a framework the common channel checks and the replay of the shared admission apply first, as before. A statement that they refuse only for the shapes above, and that the admission of this study admits, is admitted as written. This gives the frameworks every shape the native route may use.

## Requests And Evidence

The first request of every position depends only on the question and the release. Its digest is registered before any dispatch, for all 90 positions, and a repeat has the request of its original. A later request of a position depends on the replies, so it cannot be registered; it is bound when it is sent.

- Before a position sends anything, its private marker is written. A position with a marker is never started again, whatever happened to it.
- Before each request, a marker of that call is written with the digest of the request. After it, the reply is saved whole, or the reason there is none.
- A request is sent once. A request that gets no reply is not sent again: the position ends there and earns zero.
- After each position, and when a dispatch starts again, the digest of every capture file is recorded in `captures.json`. A recorded file must stay as it is. The collection of the decisions and the independent verifier refuse a folder whose files differ from the record, and the archive pins the digest of the record.
- The decision of a position is rebuilt offline from its saved calls. The configuration runs again on the saved replies and must send exactly the saved requests, in order.
- The access token is in no marker, reply, record, log or report.

### When The Deployment Cannot Be Asked

Some faults would meet the next request too: no access token, a refusal of the identity (401, 403), a limit of the service (429), a fault of the service (5xx), a deployment out of reach, a reply that breaks off. Dispatch then stops before another position is marked, and says why. Before each position is marked, the token is taken or renewed; without a token no position is marked.

The position in flight when the fault came is not spared. It keeps its marker, it is closed with the calls it made, it is never sent again, and it is decided from what was saved: it earns zero, and it counts as an attempt when a complete earlier reply of it was one. A later run of the dispatch sends the positions that were not started, in order. A refusal that belongs to one request, such as another 4xx or a reply that is no JSON object, ends its position and dispatch goes on.

### Attempts

A position counts as an attempt when any of its complete replies was an attempt at a figure, also when a later reply refuses. This applies the first protocol, which counts attempts later rejected, to a position of several calls. A configuration that first writes a statement for a missing fact and then names the fact has attempted.

A reply cut at the token cap is not read, for any configuration, whatever text it holds. A position that holds a cut reply and no complete reply that was an attempt has an unknown attempt. On a missing fact an unknown attempt is counted apart from an attempt, by the same rule for all five. For Ontaix it fails the fifth criterion as an attempt does.

The order of the configurations rotates as before, each calendar question is repeated once per configuration, and all 90 positions are kept.

## Spending Cap

The cost of a call is its reported input tokens at EUR 2.19 per million plus its reported output tokens at EUR 10.94 per million. The dispatch takes a cap in euros. Before a position opens, the sum spent so far plus a reserve for three calls of 16,000 input tokens and 1,600 output tokens must fit under the cap, or dispatch stops there and the remaining positions are not sent. The sum counts every saved reply of the run, so a restart continues the same count.

A run that stopped, at the cap or at a fault, can be collected as it stands. A position that was not sent is recorded as not sent and earns zero. When the dispatch is run again later, the decisions are collected again: the earlier file is set aside under the number of positions it held, provided every decision it held is unchanged, and the new file takes its place.

## Reads On Trino

The reads follow the first protocol. The coordinator ends a query after 20 seconds. Such a query is a failed read: its event is kept in the control log, the cell earns nothing, and the query is not sent again.

## Criteria, And What A Tie Means

The five criteria are those of the first protocol, unchanged: at least 14 of 15; more correct answers than each of the four other configurations; no wrong Ontaix figure, repeats and witnesses included; every admitted native original passes its witness; no native attempt on a missing fact.

On the same hosted model the frameworks rise too. A tie with a framework on correct answers fails the second criterion as it is written: "more" is strict. If that happens the result says so, the candidate does not qualify for an independent confirmation, and the criterion is not reread after the fact. The report then gives, beside the scores, what separates the configurations: wrong figures, attempts on a missing fact, witness failures, calls, tokens, cost and time. Whether a later study should replace the second criterion is a decision for the owner, taken before a new bank is written.

## Report

The report of the first protocol, with these figures per configuration added: model calls used, input and output tokens, cost in euros, and seconds of model time. Local and hosted times of the earlier studies do not compare with these.

## What Reaches The Hosted Model

The data of this study are synthetic. A request holds the authorised schema, the glossary of the release, the question, earlier replies of the same position and the findings described above. No row and no result of a query is sent. The deployment processes data in the EU data zone.

## A Rehearsal Is Not A Result

The harness is rehearsed on the spent bank of the second study before the candidate is frozen. That bank is published, so a rehearsal measures the harness and nothing blind. Its figures are never reported as a result of this study.

## Files Of This Study

| Second Study | This Study |
|---|---|
| `trial/pipeline_six.py` | `trial/pipeline_seven.py`, with the framework processes `trial/pipeline_seven_peers.py`, `trial/pipeline_seven_haystack.py` and `trial/pipeline_seven_pydantic.py` |
| The shared screen | `trial/pipeline_seven_admission.py` |
| The local model | `trial/pipeline_seven_model.py`: the calls, the markers and the spending cap |
| `trial/portable_score.py` | `trial/pipeline_seven_score.py` |
| `trial/pipeline_six_inputs.py` | `trial/pipeline_seven_inputs.py` |
| `trial/pipeline_six_study.py` | `trial/pipeline_seven_study.py` |
| `trial/pipeline_six_audit.py` | `trial/pipeline_seven_audit.py` |
| `trial/pipeline_six_replay.py` | `trial/pipeline_seven_replay.py` |
| `trial/pipeline_six_population.py` | `trial/pipeline_seven_population.py` |
| `trial/pipeline_six_python.py` | `trial/pipeline_seven_python.py`, written by an author |
| `trial/pipeline_six_sqlite.py` | `trial/pipeline_seven_sqlite.py`, written by another author |
| `trial/pipeline_six_witnesses.py` | `trial/pipeline_seven_witnesses.py`, written by a third author |
| `trial/span_evidence_choice_path.py` as the native path | `trial/span_draft_path.py` as the native path, with its chosen checks and its repair turn |

This page, the native path, the comparison and its modules, the generator and the [eligibility criteria](../../../../packages/engine/trial/paired_screen.py) are frozen in one clean commit before any author is briefed. The authors receive the [authoring brief](authoring.md) and nothing else. The bank is fresh: the uniqueness check rejects every question of every earlier bank, both multistage banks included. The earlier results are preserved. The replay of the first study verifies on this branch. The replay of the second study verifies at its own archive, registration commit `dd03863` on branch `qa/pipeline-six`; on this branch it does not, because later development changed files that its registration pins, the modules of the `span_evidence` family. Those files are not changed back.
