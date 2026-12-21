# Typed proposal development test

Freeze the planner, both compilers and the approval functions at
96983fb before opening the new question file. 21 December 2026 in Paris.
Use the same verified local model, CPU runtime and generation settings
as the [five-framework protocol](../local-frameworks/protocol.md).
No network providers or external customer data.

Use twelve independently authored questions in the sales control
domain with nine available selections and three ambiguities or
unavailable requests. Supply the catalog and question to the planner
once. Do not send target mappings, test keys, tenant filters or data.
One shot, no constrained decoding, tools, retry or correction.
Permit EAST and WEST. Keep all earlier scores unchanged.

Compare the typed proposal against the author's selection after
strict validation. Preserve ordering of group keys. Treat omitted
defaults and set-equivalent member filters as equal. An answer must
match the intended selection and match the independent scalar or grouped
reference on all 32 synthetic populations including the empty population.
A correct refusal requires the exact empty JSON object. Count all other
failures. Measure first-pass generation only. Record false acceptance,
wrong figures, prompt and answer tokens, timing and truncation.
Record all planner or capture failures. Keep all twelve in the denominator.

Compile the same selected intent to SQL and DAX after separate role
checks on both bindings. Run approved SQL in restricted DuckDB.
Check the XMLA serialization, including the actual bound parameters.
Do not claim live Power BI results or production readiness. Report
structural DAX verification separately. One local model and familiar
schemas cannot establish comparative leadership.
