# Which correction helps after an unapproved self-join?

20 December 2026 · T-001 · US-141 · Local trial

**Guided retries improved all three adapters.** On 32 answerable attempts
LangChain gave 30 exact figures, LlamaIndex 28 and native 25. Native gained
nine over plain feedback and still missed seven. Keep native selected and the
guidance experimental. Test better first drafts and the remaining refusals on
another release before considering a change.

## Scores

The [20 questions](questions.json) include 16 answerable questions and four
missing facts. Each ran forward and in reverse order. An answer had to give
one exact integer on **all three** populations. Each row below has 32 supported
attempts plus eight unsupported ones. A block means the draft failed validation
before planning. A false refusal means the adapter declined an answerable
request. The gap column counts refusals naming the required missing fact.

| Adapter | Policy | Exact /32 | Block | False refusal | Null | Gap /8 | Total /40 |
|---|---|---:|---:|---:|---:|---:|---:|
| Native | First only | 11 | 19 | 2 | 0 | 6 | 17 |
| Native | Plain | 16 | 12 | 4 | 0 | 6 | 22 |
| Native | Guided | 25 | 5 | 2 | 0 | 6 | 31 |
| LangChain | First only | 18 | 12 | 2 | 0 | 8 | 26 |
| LangChain | Plain | 23 | 6 | 2 | 1 | 8 | 31 |
| LangChain | Guided | 30 | 0 | 2 | 0 | 8 | 38 |
| LlamaIndex | First only | 17 | 13 | 2 | 0 | 8 | 25 |
| LlamaIndex | Plain | 24 | 6 | 2 | 0 | 8 | 32 |
| LlamaIndex | Guided | 28 | 2 | 2 | 0 | 8 | 36 |

All 24 original unsupported requests were declined. No SQL for them was
proposed or run. The [registered rule](protocol.md) requires a standalone
noun. Native returned `PrintLine.PaperColor` twice on U03. Both identify the
missing color to a reader but miss the word boundary. Giving credit for that
compound name would add two to every native total. The original scores stand.
Native also named a relationship or order event alongside the customer
identifier twice on U04. The other answers often explained the need to
associate an absent identifier with a run or line. The noun check cannot
certify that every detail of an explanation was necessary.

No malformed responses, planner failures or wrong non-null numbers occurred.
One plain LangChain retry for A08 used the last date in the entire table.
It returned null three times. The expected sheet counts for errors on the
last day **of each run** were 1,752, 3,783 and 11,184. One failed decision
therefore accounts for three unusable reads.

## What changed

One first draft per adapter, question and order was shared across policies.
Only explicit unapproved self-joins qualified. Both retries were fresh
calls with the same feedback across adapters. Guided added general advice on
ordering, ties and qualifying groups. Neither included the first SQL or any
answer. The policies are alternatives. Each gets at most two calls per
question. This tests prompting through adapters, separate from the native
production retry loop. The [plan](protocol.md) fixes the text and decision
rule. It was sealed before inspecting the questions.

| Adapter | Eligible | Recovered plain → guided | Forward exact /16 | Reverse exact /16 | Questions improved |
|---|---:|---:|---:|---:|---:|
| Native | 17 | 5 → 14 | 7 → 12 | 9 → 13 | 6 |
| LangChain | 12 | 5 → 12 | 12 → 15 | 11 → 15 | 4 |
| LlamaIndex | 11 | 7 → 11 | 12 → 14 | 12 → 14 | 2 |

On the 11 question and order pairs where **all three** were blocked by a
self-join, plain recovered 3, 4 and 7 respectively. Guided recovered 8, 11
and 11. That subset covers A02 in reverse and A08 through A12 in both
orders. Within each adapter guided lost no correct answer and added no new
wrong number, invalid shape, false refusal or false acceptance. All three
met the threshold for further testing. Orders and populations repeat the same
questions. Small differences here cannot establish a market ranking.

### Seven remaining native misses with guidance

- A01 was refused twice. Native questioned whether Run ID grouped lines.
  Both libraries answered it and refused A07 twice because the run start
  date was unspecified. The [author](rules.json) defines the first day
  from observed lines. Test explicit run definitions separately.
- A08 in reverse and A12 twice still failed validation. Two drafts tried
  another self-join. One lacked a join condition. A12 requires retaining
  all days once any one day meets three conditions.
- A15 and A16 in forward order used a zero branch outside the accepted
  single-aggregate grammar. LlamaIndex also lost both A15 attempts to this
  check. LangChain passed all four rate cases. These four blocked drafts
  were never executed. Their numerical correctness remains unknown.

All three got all four basic line attempts right. The two questions on tied
days yielded 3/4, 2/4 and 2/4 with guidance, in native, LangChain and
LlamaIndex order. The four whole-run questions yielded 6/8, 8/8 and 8/8.
On A11 the correct line counts were 0, 0 and 13. Testing just the two
smaller populations could have rewarded an empty selection. No generated
line reached 5,000 cents. All six A13 drafts explicitly checked that upper
bound, but these data alone cannot detect an omitted check. Include lines
at and above the threshold in a separate test.

### Separate rate diagnostic

After inspecting the first SQL, we repeated the eight admitted rate drafts
without edits on [three targeted cases](rate-checks.md). All 24 reads were
exact. Five out of eleven yielded 4,545 per ten thousand, the exact half
at one out of 32 rounded to 313 and no eligible rows gave zero. Median and
maximum SELECT times were 40.6 and 78.3 ms. These 93 extra lines test small
denominators only. They are excluded from the comparison. The
[Trino decimal rules](https://trino.io/docs/current/functions/decimal.html)
motivate testing precision separately before changing the contract.

## Time and usage

Milliseconds show median / maximum. HTTP sums the provider calls used for
each of 40 decisions. SELECT times are per admitted read, excluding planning,
setup and adapter overhead. Faster queries may reflect a different mix of
admitted questions. Tokens show input / output with zero cached tokens.
Estimates use EUR 2.187685 per million uncached input tokens and EUR
10.938426 per million output tokens. They exclude infrastructure.

| Adapter | Policy | Calls | Tokens | Estimated EUR | HTTP ms | Reads | SELECT ms |
|---|---|---:|---:|---:|---:|---:|---:|
| Native | First only | 40 | 19,084 / 3,241 | 0.0772 | 1,187 / 1,722 | 33 | 50 / 122 |
| Native | Plain | 57 | 27,513 / 4,599 | 0.1105 | 1,331 / 2,800 | 48 | 48 / 122 |
| Native | Guided | 57 | 28,482 / 4,874 | 0.1156 | 1,331 / 3,132 | 75 | 46 / 122 |
| LangChain | First only | 40 | 14,484 / 2,536 | 0.0594 | 980 / 2,238 | 54 | 56 / 229 |
| LangChain | Plain | 52 | 19,040 / 3,317 | 0.0779 | 1,040 / 2,913 | 72 | 54 / 229 |
| LangChain | Guided | 52 | 19,724 / 3,519 | 0.0816 | 1,040 / 3,655 | 90 | 52 / 229 |
| LlamaIndex | First only | 40 | 14,124 / 2,488 | 0.0581 | 973 / 1,516 | 51 | 61 / 292 |
| LlamaIndex | Plain | 51 | 18,204 / 3,205 | 0.0749 | 1,001 / 2,764 | 72 | 56 / 292 |
| LlamaIndex | Guided | 51 | 18,831 / 3,380 | 0.0782 | 1,001 / 2,879 | 84 | 54 / 292 |

Do not sum the rows. The 120 shared first calls cost an estimated EUR
0.1947. Both sets of 40 corrections together cost EUR 0.1493. The total for
200 observed calls was EUR 0.3440. With guidance LlamaIndex used the least
estimated spend and had the lowest median HTTP time. Native used 57 calls
because it had the most eligible rejections. All used the same approved EU
model snapshot `gpt-6-sol-2026-09-22` with no service retries. Region
and retry settings were checked at run time. The logs confirm the model and usage.
They cannot independently establish the deployment region or retry settings.

## Evidence and limits

The question author, [generator](../../../../packages/engine/trial/press_data.py),
[Python calculator](../../../../packages/engine/trial/press_math.py) and
[SQLite calculator](../../../../packages/engine/trial/press_sqlite.py)
worked separately. All 48 primary reference integers agreed. One synthetic
table contained 81, 368 and 883 lines in 23, 93 and 207 runs. The same
release text and scalar requirements went through the three real templates.
Their formatting and adapter instructions differed. The
[native prompt](../../../../packages/engine/ontaix_engine/native/prompts.py)
already warns against inventing a self-join and asks for missing fields in
`Concept.Property` form. This format matters for the U03 literal check. The
[adapter](../../../../packages/engine/trial/meter_peers.py) checks LangChain
Classic 1.1.0 and LlamaIndex Core 0.14.26. All proposals faced the same
release, physical table and aggregate checks. The isolated Trino 484
coordinator used a separate setup identity and was removed.

Primary sources checked on 20 December 2026 informed this design. The
[LangChain SQL chain](https://github.com/langchain-ai/langchain/blob/master/libs/langchain/langchain_classic/chains/sql_database/query.py)
accepts table context. The
[LlamaIndex SQL retriever](https://github.com/run-llama/llama_index/blob/main/llama-index-core/llama_index/core/indices/struct_store/sql_retriever.py)
can return SQL for separate verification.
[Trino window functions](https://trino.io/docs/current/functions/window.html)
distinguish a unique row number from tied ranks. A single chosen row
cannot represent every line on a boundary day.

From `packages/engine` with the trial and comparison environments installed,
run `.venv/Scripts/python.exe -B -m trial.print_score` offline. The
[scorer](../../../../packages/engine/trial/print_score.py) reconstructs all
200 request hashes, validates pairings, checks the sources and binds 1,000
unique Trino events to statements, identities and outcomes. Those include
37 setup events, 54 view and content checks, and 303 reads with two plans
each. A further 108 events cover the rate diagnostic. No saved SQL is sent
to a model or database in replay. The local logs preserve parsed responses
and timings. The original T-001 scores and engine defaults are unchanged.
