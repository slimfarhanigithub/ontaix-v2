# Reviewable proposals from business wording

21 December 2026 in Paris. This opt-in parser proposes a selection
for review. It has no provider, execution path or effect on ordinary Ask.
Use the planner with an approved English vocabulary and a read grant.
After a person reviews the choices, check the text again through
[explicit confirmation](../explicit-query-checks/README.md) and apply
the current grant at the data plane. Never accept a catalog, access
record or confirmation from a language model.

## Design

[Microsoft's guidance on business terms](https://learn.microsoft.com/en-us/power-bi/natural-language/q-and-a-best-practices)
describes the ambiguity of names shared between fields. [Snowflake's
verified query guidance](https://docs.snowflake.com/en/user-guide/views-semantic/verified-query-repository)
works with logical catalog names. Here the release must explicitly
approve each synonym, any counted field and each dimension whose
member codes can stand alone. Never infer a field from a physical
column name. A hidden or unknown member receives the same clarification.

The [reader](../../../../packages/engine/ontaix_engine/analytics/question_grounding.py)
requires a complete request of up to 160 tokens and 2,000 ASCII
characters. It supports a single metric, membership conditions,
grouping, an inclusive [calendar interval](../../../../packages/engine/ontaix_engine/analytics/question_calendar.py)
and a global ranking. It rejects conflicting combinations such as
grouping by the very shops the user asked to combine. It cannot
interpret general business prose or arbitrary follow-up questions.
The review wording includes only explicit choices. Filtering, scope,
target permissions and approval checks remain mandatory.

## Development evidence

The [tests](../../../../packages/engine/tests/test_question_grounding.py)
preserve all three previously seen banks. They check the proposed
selection against the original author's reference and confirm it
through both planner targets. A clarification receives no answer
credit. No model or database was called in this regression.

| Archived set | Exact / answerable | Unanswered | Missing facts withheld |
|---|---:|---:|---:|
| [Initial](../typed-local/questions.json) | 4/9 | 5 | 3/3 |
| [First](../typed-schema/first.json) | 5/9 | 4 | 3/3 |
| [Second](../typed-schema/second.json) | 5/9 | 4 | 3/3 |

No wrong selection passed these controls. The 13 missed requests
include compound rankings, implicit relationships and unfamiliar
descriptions of a count. These were development examples.
They give no new blind score or performance comparison.
Keep all three original generation scores unchanged.

From `packages/engine` run the following regression.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_question_grounding.py
```
