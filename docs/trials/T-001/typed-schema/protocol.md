# Scoped output schema pilot

21 December 2026 in Paris. Freeze before receiving new questions.
Keep the [first typed result](../typed-local/README.md) intact.
Retain exactly the same planner, visible keys, user permissions,
runtime, CPU configuration, response limit, scoring and synthetic
inputs. One general parameter changes. Pass a JSON schema built
from authorized logical field names with the request. Offer either
an empty object or a closed selection with explicit defaults. Dates,
ranking, scope and release checks still run independently.

Register two disjoint sets of 12 new questions. Each has nine
answerable requests and three requiring clarification or refusal.
Use two independent authors. Neither has access to the other set
before authorship or any relevant test results. No response
information may be used to change the second run. One independent
request per question, no retries, all failures retained. Do not
reuse exact questions from the first study. The runtime first
passed a syntax smoke test in an unrelated priced-item domain.

Score the typed intent only when the checked proposal and all 32
population results match. Score a gap only for an empty JSON object.
Report both sets separately. Do not pool scores with previous trials.
The two question sets share the sales schema. They test generalization
to new wording within that schema only and cannot establish superiority.
No live Power BI execution or hosted generation is authorized here.
