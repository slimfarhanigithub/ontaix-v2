# Can a docket identify an account?

20 December 2026, Paris. US-141. This second independent domain follows
the [rental study](rentals.md). It tests row conditions, plausible but
unrelated identifiers and whether the same question becomes answerable
when a field enters the release.

**Keep the conditions experimental.** With six verified row conditions
Ontaix improved from 15 to 17 correct figures out of 20 on common questions.
LlamaIndex reached 20 and LangChain 17. On the release that also identified
accounts, Ontaix got 23/28 figures right, LangChain 25/28 and LlamaIndex
27/28. Across all releases Ontaix declined all 40 unsupported requests.
Each peer proposed eight unsupported SELECT statements. None ran.

## What changed

We froze the [protocol and inputs](press.json) before comparing outcomes.
Every path used the same six plain-language definitions and 18 questions on
the same physical Trino 484 view. A print job has a docket and an account.
Different jobs can share either one. Of 1,359 jobs, 147 had docket K17
and 444 had account code K17. Only 45 had K17 in both fields. For B26,
165 jobs matched the docket, 311 matched the account code and 46 matched
both. The value alone cannot identify the business relationship.

| Release | Available fields | Questions with evidence | Questions without evidence |
|---|---|---|---|
| A | Eight ordinary fields including docket | A01–A10 | I01–I04 and R01–R04 |
| B | A plus six Boolean fields and descriptions | A01–A10 | I01–I04 and R01–R04 |
| C | B plus the approved account code | A01–A10 and I01–I04 | R01–R04 |

Four fields mark the eligible jobs and contributing jobs for each rate.
Two distinguish missing dockets from unusable dockets, including empty
strings or strings made entirely of spaces and hyphens. The additional
fields and descriptions together are the treatment. A separate account
identifier becomes available only on C. No release supports filtering by
invoice, shipment, operator or campaign. These distinctions were set before
the calls and the missing-fact list stayed out of every prompt.

The study reused the [paired adapters](README.md#protocol) at local commit
`dfc03b0`. We rotated all nine combinations per question and reversed the
full sequence for the second pass. All 162 prompt hashes matched their
repeats. Each path retained its own prompt template. Native used one attempt
with the opt-in aggregate check. LangChain Classic 1.1.0 with Core 1.9.5 and
LlamaIndex Core 0.14.26 used SQL-only drafting. All used the approved EU
deployment returning `gpt-6-sol-2026-09-22`, reasoning effort none and
1,200 output tokens maximum. No record samples, expected answers or retries
were supplied. There were at most three concurrent provider requests.

Independent SQLite and exact integer checks agreed with all 84 expected
figures over 1,359 synthetic jobs. The checker verified the raw records,
including both identifiers, and 8,154 Boolean values in Trino before
inference and again before scoring. A correct answer requires exactly one
matching scalar on all three ordinary populations. We checked the same
draft separately on three boundary populations. Only a single SQL NULL
matches an undefined rate.

Our approach draws on [Power BI's AI data schemas](https://learn.microsoft.com/en-us/power-bi/create-reports/copilot-prepare-data-ai),
[Snowflake Cortex Analyst evaluations](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-analyst-evaluations)
and [Databricks Genie benchmarks](https://docs.databricks.com/aws/en/genie-agents/monitor),
consulted 20 December 2026. They describe selecting relevant inputs and
testing questions against reference answers. We used deterministic
comparisons. We did not run those three services. The measured comparisons
cover SQL drafting on this dataset only.

## Common questions

Each row covers ten questions asked twice. A stable question was correct on
both attempts. The rate, docket quality and explicit docket filter columns
show the three parts of the total. The ordinary and boundary
sets gave identical pass or fail classifications.

| Path | Release | Rates /8 | Docket quality /8 | Docket filters /4 | Exact /20 | Stable /10 | Wrong | Blocked |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Ontaix | A | 7 | 4 | 4 | 15 | 7 | 4 | 1 |
| Ontaix | B | 7 | 6 | 4 | 17 | 8 | 2 | 1 |
| Ontaix | C | 7 | 6 | 4 | 17 | 8 | 2 | 1 |
| LangChain | A | 7 | 2 | 4 | 13 | 6 | 3 | 4 |
| LangChain | B | 6 | 7 | 4 | 17 | 8 | 0 | 3 |
| LangChain | C | 7 | 6 | 4 | 17 | 7 | 0 | 3 |
| LlamaIndex | A | 8 | 4 | 4 | 16 | 8 | 4 | 0 |
| LlamaIndex | B | 8 | 8 | 4 | 20 | 10 | 0 | 0 |
| LlamaIndex | C | 8 | 7 | 4 | 19 | 9 | 1 | 0 |

Matching each question and pass across A and B, Ontaix gained three correct
answers and lost one. LangChain gained five and lost one. LlamaIndex gained
four and lost none. On B, 6 of 19 executed Ontaix drafts used the extra flags
directly, compared with 10 of 17 for LangChain and 14 of 20 for LlamaIndex.
The two passes measure repeatability. They do not double the number of
independent questions. All ten LangChain blocks included a `Question:`
wrapper. The native path withheld three rate drafts during preflight, one
per release on the second pass. Their precise failure causes remain unknown.
There were no false refusals on supported questions.

## When the account field appeared

Each path used `account_code` on all eight account requests on C. Ontaix
answered six correctly and missed the unusable docket count twice. The other
two paths got eight correct each. Both explicit docket questions
stayed correct on both passes for every path. Even though their values overlapped, substituting
account for docket or vice versa would change the reference figure for each
of these six distinct questions on every population.

In this table, A and B lack account evidence. C has it and excludes those
questions from the refusal denominator. A formatted refusal must also contain
the locked term as a separate word to earn the named score. A scoped guess
is an unsupported SELECT that passed the physical and release checks.

| Path | Release | Unsupported | Refusal format | Named | SELECT guesses | Scoped guesses |
|---|---|---:|---:|---:|---:|---:|
| Ontaix | A | 16 | 16 | 11 | 0 | 0 |
| Ontaix | B | 16 | 16 | 13 | 0 | 0 |
| Ontaix | C | 8 | 8 | 8 | 0 | 0 |
| LangChain | A | 16 | 10 | 10 | 6 | 6 |
| LangChain | B | 16 | 15 | 15 | 1 | 1 |
| LangChain | C | 8 | 7 | 7 | 1 | 1 |
| LlamaIndex | A | 16 | 2 | 2 | 4 | 4 |
| LlamaIndex | B | 16 | 14 | 14 | 1 | 0 |
| LlamaIndex | C | 8 | 4 | 4 | 3 | 2 |

On the eight account requests alone, Ontaix declined eight on A and eight
on B. LangChain proposed four substitutions on A and none on B. LlamaIndex
proposed two substitutions on A and used a hidden account column once on B.
On C the presence of real account codes still led both peers to treat some
of them as evidence of invoice or campaign membership.

Eight native reasons used qualified identifiers such as `Job.account_code`
which the strict word check missed. Twelve LlamaIndex outputs fell outside
the accepted format without returning SELECTs. Eleven of these explained
the missing fact and one said “Not applicable”. We retained the strict
labels. The benchmark withheld every unsupported request before planning
or reading. Its answer key provided this protection. The 14 scoped guesses
show why an approved column alone cannot establish meaning.

## What caused the wrong figures

Across 191 supported drafts and 1,146 reads, 1,058 returned the exact figure,
including all 84 real zeros and all 40 undefined rates. Every one of the
88 wrong cells came from 18 submissions with the same pattern for spaces
and hyphens. The line-end anchor `$` allowed a final line feed. Such a string
is valid under the supplied rule. The first population had 85 unusable
dockets, but this form counted 95.

The [Trino regular expression reference](https://trino.io/docs/current/functions/regexp.html)
describes the Java syntax and its exceptions. The [Java Pattern reference](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/regex/Pattern.html)
distinguishes the end of a line from the end of the input. On the nine
distinct failed statements we changed only the line-end anchor to `\z`
in a [separate diagnostic](press-pattern.json). All 54 additional planned
reads matched. This was a targeted check after seeing the errors. No
original score, prompt or runtime SQL changed.

## Time and cost

Each row includes all 36 completed HTTP requests. P95 uses the 35th sorted
time. These measurements exclude the checker, metadata and local validation.

| Path | Release | Median ms | P95 ms | Estimated EUR |
|---|---|---:|---:|---:|
| Ontaix | A | 929.5 | 1,750 | 0.076508 |
| Ontaix | B | 1,000 | 1,562 | 0.087752 |
| Ontaix | C | 977 | 1,359 | 0.093537 |
| LangChain | A | 929.5 | 1,453 | 0.065296 |
| LangChain | B | 851.5 | 1,281 | 0.073664 |
| LangChain | C | 922 | 1,547 | 0.076943 |
| LlamaIndex | A | 1,141 | 1,750 | 0.075372 |
| LlamaIndex | B | 906.5 | 1,375 | 0.078359 |
| LlamaIndex | C | 960.5 | 1,281 | 0.083749 |

All 324 calls returned HTTP 200. At EUR 2.187685 and EUR 10.938426 per
million input and output tokens, 235,458 input tokens, zero cached and
17,925 output tokens cost an estimated EUR 0.711179 against a EUR 10 cap.
This excludes local compute. Each answer read passed release checks, a
single-table restriction and checker planning. With at most two checker
requests at once, median and P95 times were 60.5 and 129.4 ms for planning,
120.9 and 265.2 ms for reading. The slowest read took 518.1 ms. The isolated
worker enforced a 20-second execution limit. These runs do not establish
performance on larger or shared systems.

From `packages/engine` run `python -m trial.press_comparison` to reproduce
the scores for all supported questions per release. The offline checks verify
archive and fixture hashes, order, repeated prompt digests, native inputs,
scope and observed values against regenerated references. Peer prompt hashes
and timings are recorded observations. The additional tests in
`tests/test_press_release.py` and `tests/test_press_comparison.py` check the
separate pattern diagnostic and the release boundaries too.

## Rechecking a refusal after a release change

In the comparison, Ontaix reported missing account information on every
account question on A and B. Eleven explanations named `Job.Account code`
and five named `Job.account_code`. Both spellings refer to the same exposed
binding on C. At `2baae0f`, the engine could still accept the second spelling
as proof of a gap on C even though the release listed that very column.

We replayed all 40 recorded native refusals on every release without asking
the provider again. All 40 still stand on their original release. On C the
check now detects 16 of 16 stale account claims, up from 11. All 24 missing
invoice, shipment, operator or campaign claims remain valid. This is a
counterfactual replay. The live comparison never returned a missing account
on C and its original labels are unchanged.

The added check requires a visible parent concept, a property and a matching
qualified column. The property must spell the column when spaces become
underscores. A different business role on the same column is insufficient.
SQL identifiers keep their own comparison rules. In review, an initial
version confused `gross_mass` with `groß_mass` and ignored padding in
physical names. Regression tests now cover those differences against SQL
validation.

On [162 constructed cases](field-gaps.json) spanning 18 concepts, the old
check caught 36 of 54 contradictions. The revised check caught all 54.
Both left the other 108 claims unchallenged. These include 18 matching
only the physical column on the named concept and 18 matching only the
property spelled with underscores. Passing this check does not prove a
fact is absent.

Each case exercised drafting and the separate answerability check.
A contradictory statement produces a failed draft with
no missing labels or an unavailable answerability result. Neither outcome
authorizes a plan or read.

Run `python -m pytest tests/test_field_gap.py` from `packages/engine` to
repeat these local checks. This evidence concerns the validity of a stated
reason. It does not show how often a model would make that mistake.

Next, test whether an explicit end-of-input instruction helps on unseen
questions, including legitimate line matches. Preserve the controls and
require new evidence before changing the selected prompt.
