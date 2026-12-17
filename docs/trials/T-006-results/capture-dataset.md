# Teach Bake-Off Report

Started 2026-12-17T17:00:40+00:00. Spent 11.4217 EUR of a 40.00 EUR budget (estimate before the run: 22.04 EUR).

## Finals

### Finals Ranking

| # | Configuration | Residency | Composite | Precision block | Recall block | Efficiency | Concept P | Recall (groundable) | Parent | Verb | Path | Invented | Missed | Mean level F1 | Degraded | Errors | Calls | Cost EUR | Mean s | p95 s | Output mode |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | gpt-6-sol@none | eu_data_zone | 0.885 ± 0.052 | 0.988 | 0.936 | 0.734 | 99% | 99% | 99% | 98% | 98% | 5 | 3 | 88% | 0 | 0 | 181 | 3.9675 | 2.5 | 5.0 | json_schema |
| 2 | claude-sonnet-5@none | global | 0.900 ± 0.024 | 0.978 | 0.772 | 0.811 | 99% | 87% | 97% | 97% | 94% | 6 | 70 | 67% | 5 | 0 | 186 | 1.8579 | 3.9 | 8.2 | json_schema |

### Finals By Suite

Concept F1 against groundable concepts / path accuracy / cost EUR, per suite (origin:mode).

| Configuration | dataset:speech | dataset:typed |
|---|---|---|
| gpt-6-sol@none | 99% / 97% / 2.724 | 100% / 99% / 1.243 |
| claude-sonnet-5@none | 92% / 92% / 1.336 | 94% / 99% / 0.522 |

### Finals Per Level

F1 of right-path concepts per tree level (1 = child of the company root), every level present. Expected counts in the header.

| Configuration | L1 (110) | L2 (219) | L3 (134) | L4 (51) | L5 (13) | L6 (3) | L7 (1) | L8 (0) |
|---|---|---|---|---|---|---|---|---|
| gpt-6-sol@none | 103% | 102% | 95% | 85% | 79% | 50% | 100% | 0% |
| claude-sonnet-5@none | 86% | 94% | 82% | 83% | 61% | 67% | 0% | - |

### Finals Against The Baseline

Case-level concept F1 against groundable concepts, each case's mean over repeats, minus the baseline's.

| Configuration | Baseline | Cases | Mean difference | 95% CI | Wins / ties / losses | Sign test p |
|---|---|---|---|---|---|---|
| claude-sonnet-5@none | gpt-6-sol@none | 101 | -0.025 | [-0.073, +0.024] | 6 / 79 / 16 | 0.052 |

### Finals Speech Comprehension

Each recording is sent sentence by sentence as `speech` in one session; its final drafts are scored against the gold tree. Parent at depth: expected concepts drafted under an accepted parent at the expected level. Verb: matched concepts with an accepted verb. Relation: expected relations drafted with an accepted verb. Attribute: expected taught attributes drafted on the right concept with an accepted value.

| Case | Configuration | Repeat | Sentences | Parent at depth | Verb | Relation | Attribute | Depth reached / gold | Invented | Missed |
|---|---|---|---|---|---|---|---|---|---|---|
| en-speech-adr-owner-spoken | claude-sonnet-5@none | 0 | 1 | 4/4 | 4/4 | - | - | 2 / 2 | - | - |
| en-speech-adr-owner-spoken | claude-sonnet-5@none | 1 | 1 | 4/4 | 4/4 | - | - | 2 / 2 | - | - |
| en-speech-adr-owner-spoken | gpt-6-sol@none | 0 | 1 | 4/4 | 4/4 | - | - | 2 / 2 | - | - |
| en-speech-adr-owner-spoken | gpt-6-sol@none | 1 | 1 | 4/4 | 4/4 | - | - | 2 / 2 | - | - |
| en-speech-chain-bank | claude-sonnet-5@none | 0 | 1 | 6/6 | 5/6 | - | - | 5 / 5 | - | - |
| en-speech-chain-bank | claude-sonnet-5@none | 1 | 1 | 6/6 | 6/6 | - | - | 5 / 5 | - | - |
| en-speech-chain-bank | gpt-6-sol@none | 0 | 1 | 6/6 | 5/6 | - | - | 5 / 5 | - | - |
| en-speech-chain-bank | gpt-6-sol@none | 1 | 1 | 6/6 | 5/6 | - | - | 5 / 5 | - | - |
| en-speech-chain-seven-levels | claude-sonnet-5@none | 0 | 1 | 1/11 | 10/10 | - | - | 6 / 7 | - | Practices |
| en-speech-chain-seven-levels | claude-sonnet-5@none | 1 | 1 | 0/11 | 0/0 | - | - | 0 / 7 | - | Delivery unit, Practices, Cloud, Data, Security, Migrations, Assessment, Planning, Cutover, Runbook, Rollback steps |
| en-speech-chain-seven-levels | gpt-6-sol@none | 0 | 1 | 11/11 | 11/11 | - | - | 7 / 7 | - | - |
| en-speech-chain-seven-levels | gpt-6-sol@none | 1 | 1 | 11/11 | 11/11 | - | - | 7 / 7 | - | - |
| en-speech-correction-i-meant | claude-sonnet-5@none | 0 | 1 | 3/4 | 3/4 | - | - | 2 / 2 | - | - |
| en-speech-correction-i-meant | claude-sonnet-5@none | 1 | 1 | 3/4 | 4/4 | - | - | 2 / 2 | - | - |
| en-speech-correction-i-meant | gpt-6-sol@none | 0 | 1 | 3/4 | 4/4 | - | - | 2 / 2 | - | - |
| en-speech-correction-i-meant | gpt-6-sol@none | 1 | 1 | 3/4 | 4/4 | - | - | 2 / 2 | - | - |
| en-speech-correction-lines | claude-sonnet-5@none | 0 | 1 | 4/5 | 4/4 | - | - | 2 / 2 | - | Paint shop |
| en-speech-correction-lines | claude-sonnet-5@none | 1 | 1 | 5/5 | 5/5 | - | - | 2 / 2 | - | - |
| en-speech-correction-lines | gpt-6-sol@none | 0 | 1 | 5/5 | 5/5 | - | - | 2 / 2 | - | - |
| en-speech-correction-lines | gpt-6-sol@none | 1 | 1 | 5/5 | 5/5 | - | - | 2 / 2 | - | - |
| en-speech-cross-domain-it | claude-sonnet-5@none | 0 | 1 | 0/0 | 0/0 | 2/2 | - | 0 / 0 | - | - |
| en-speech-cross-domain-it | claude-sonnet-5@none | 1 | 1 | 0/0 | 0/0 | 2/2 | - | 0 / 0 | - | - |
| en-speech-cross-domain-it | gpt-6-sol@none | 0 | 1 | 0/0 | 0/0 | 2/2 | - | 0 / 0 | - | - |
| en-speech-cross-domain-it | gpt-6-sol@none | 1 | 1 | 0/0 | 0/0 | 2/2 | - | 0 / 0 | - | - |
| en-speech-cross-domain-payroll | claude-sonnet-5@none | 0 | 1 | 1/1 | 1/1 | 2/2 | - | 3 / 3 | - | - |
| en-speech-cross-domain-payroll | claude-sonnet-5@none | 1 | 1 | 1/1 | 1/1 | 2/2 | - | 3 / 3 | Approval | - |
| en-speech-cross-domain-payroll | gpt-6-sol@none | 0 | 1 | 1/1 | 1/1 | 2/2 | - | 3 / 3 | - | - |
| en-speech-cross-domain-payroll | gpt-6-sol@none | 1 | 1 | 1/1 | 1/1 | 2/2 | - | 3 / 3 | - | - |
| en-speech-customer-also-supplier | claude-sonnet-5@none | 0 | 1 | 5/5 | 5/5 | - | - | 3 / 3 | - | - |
| en-speech-customer-also-supplier | claude-sonnet-5@none | 1 | 1 | 5/5 | 5/5 | - | - | 3 / 3 | - | - |
| en-speech-customer-also-supplier | gpt-6-sol@none | 0 | 1 | 5/5 | 5/5 | - | - | 3 / 3 | - | - |
| en-speech-customer-also-supplier | gpt-6-sol@none | 1 | 1 | 5/5 | 5/5 | - | - | 3 / 3 | - | - |
| en-speech-customer-divisions-correction | claude-sonnet-5@none | 0 | 1 | 6/6 | 6/6 | - | - | 4 / 4 | - | - |
| en-speech-customer-divisions-correction | claude-sonnet-5@none | 1 | 1 | 6/6 | 6/6 | - | - | 4 / 4 | - | - |
| en-speech-customer-divisions-correction | gpt-6-sol@none | 0 | 1 | 6/6 | 6/6 | - | - | 4 / 4 | - | - |
| en-speech-customer-divisions-correction | gpt-6-sol@none | 1 | 1 | 6/6 | 6/6 | - | - | 4 / 4 | - | - |
| en-speech-demo-talk | claude-sonnet-5@none | 0 | 2 | 0/0 | 0/0 | - | - | 0 / 0 | - | - |
| en-speech-demo-talk | claude-sonnet-5@none | 1 | 2 | 0/0 | 0/0 | - | - | 0 / 0 | - | - |
| en-speech-demo-talk | gpt-6-sol@none | 0 | 2 | 0/0 | 0/0 | - | - | 0 / 0 | - | - |
| en-speech-demo-talk | gpt-6-sol@none | 1 | 2 | 0/0 | 0/0 | - | - | 0 / 0 | - | - |
| en-speech-false-starts | claude-sonnet-5@none | 0 | 1 | 3/3 | 3/3 | - | - | 3 / 3 | - | - |
| en-speech-false-starts | claude-sonnet-5@none | 1 | 1 | 3/3 | 3/3 | - | - | 3 / 3 | - | - |
| en-speech-false-starts | gpt-6-sol@none | 0 | 1 | 3/3 | 3/3 | - | - | 3 / 3 | - | - |
| en-speech-false-starts | gpt-6-sol@none | 1 | 1 | 3/3 | 3/3 | - | - | 3 / 3 | - | - |
| en-speech-fibre-order | claude-sonnet-5@none | 0 | 1 | 5/5 | 5/5 | - | - | 4 / 4 | - | - |
| en-speech-fibre-order | claude-sonnet-5@none | 1 | 1 | 5/5 | 5/5 | - | - | 4 / 4 | - | - |
| en-speech-fibre-order | gpt-6-sol@none | 0 | 1 | 5/5 | 5/5 | - | - | 4 / 4 | - | - |
| en-speech-fibre-order | gpt-6-sol@none | 1 | 1 | 5/5 | 5/5 | - | - | 4 / 4 | - | - |
| en-speech-five-kinds-then-fragments | claude-sonnet-5@none | 0 | 3 | 9/9 | 9/9 | - | - | 3 / 3 | - | - |
| en-speech-five-kinds-then-fragments | claude-sonnet-5@none | 1 | 3 | 8/9 | 8/8 | - | - | 3 / 3 | - | Cloud certifications |
| en-speech-five-kinds-then-fragments | gpt-6-sol@none | 0 | 3 | 9/9 | 9/9 | - | - | 3 / 3 | - | - |
| en-speech-five-kinds-then-fragments | gpt-6-sol@none | 1 | 3 | 9/9 | 9/9 | - | - | 3 / 3 | - | - |
| en-speech-grouping-count-corrected | claude-sonnet-5@none | 0 | 1 | 4/4 | 4/4 | - | - | 2 / 2 | - | - |
| en-speech-grouping-count-corrected | claude-sonnet-5@none | 1 | 1 | 4/4 | 4/4 | - | - | 2 / 2 | - | - |
| en-speech-grouping-count-corrected | gpt-6-sol@none | 0 | 1 | 4/4 | 4/4 | - | - | 2 / 2 | - | - |
| en-speech-grouping-count-corrected | gpt-6-sol@none | 1 | 1 | 4/4 | 4/4 | - | - | 2 / 2 | - | - |
| en-speech-grouping-offerings | claude-sonnet-5@none | 0 | 1 | 6/6 | 6/6 | - | - | 4 / 4 | - | - |
| en-speech-grouping-offerings | claude-sonnet-5@none | 1 | 1 | 6/6 | 6/6 | - | - | 4 / 4 | - | - |
| en-speech-grouping-offerings | gpt-6-sol@none | 0 | 1 | 6/6 | 6/6 | - | - | 4 / 4 | - | - |
| en-speech-grouping-offerings | gpt-6-sol@none | 1 | 1 | 6/6 | 6/6 | - | - | 4 / 4 | - | - |
| en-speech-grouping-teams-corrected | claude-sonnet-5@none | 0 | 1 | 4/4 | 4/4 | - | - | 3 / 2 | - | - |
| en-speech-grouping-teams-corrected | claude-sonnet-5@none | 1 | 1 | 4/4 | 4/4 | - | - | 3 / 2 | - | - |
| en-speech-grouping-teams-corrected | gpt-6-sol@none | 0 | 1 | 4/4 | 4/4 | - | - | 3 / 2 | - | - |
| en-speech-grouping-teams-corrected | gpt-6-sol@none | 1 | 1 | 4/4 | 4/4 | - | - | 3 / 2 | - | - |
| en-speech-hesitation-month-end | claude-sonnet-5@none | 0 | 1 | 3/3 | 3/3 | - | - | 3 / 3 | - | - |
| en-speech-hesitation-month-end | claude-sonnet-5@none | 1 | 1 | 3/3 | 3/3 | - | - | 3 / 3 | - | - |
| en-speech-hesitation-month-end | gpt-6-sol@none | 0 | 1 | 3/3 | 3/3 | - | - | 3 / 3 | - | - |
| en-speech-hesitation-month-end | gpt-6-sol@none | 1 | 1 | 3/3 | 3/3 | - | - | 3 / 3 | - | - |
| en-speech-is-a-elliptical | claude-sonnet-5@none | 0 | 1 | 4/4 | 4/4 | - | - | 2 / 2 | - | - |
| en-speech-is-a-elliptical | claude-sonnet-5@none | 1 | 1 | 4/4 | 4/4 | - | - | 2 / 2 | - | - |
| en-speech-is-a-elliptical | gpt-6-sol@none | 0 | 1 | 4/4 | 4/4 | - | - | 2 / 2 | - | - |
| en-speech-is-a-elliptical | gpt-6-sol@none | 1 | 1 | 4/4 | 4/4 | - | - | 2 / 2 | - | - |
| en-speech-it-relations | claude-sonnet-5@none | 0 | 1 | 0/0 | 0/0 | 1/2 | - | 0 / 0 | - | - |
| en-speech-it-relations | claude-sonnet-5@none | 1 | 1 | 0/0 | 0/0 | 2/2 | - | 0 / 0 | - | - |
| en-speech-it-relations | gpt-6-sol@none | 0 | 1 | 0/0 | 0/0 | 1/2 | - | 0 / 0 | Orders | - |
| en-speech-it-relations | gpt-6-sol@none | 1 | 1 | 0/0 | 0/0 | 1/2 | - | 0 / 0 | Orders | - |
| en-speech-kinds-then-badge | claude-sonnet-5@none | 0 | 1 | 8/8 | 8/8 | 1/1 | - | 3 / 3 | - | - |
| en-speech-kinds-then-badge | claude-sonnet-5@none | 1 | 1 | 8/8 | 8/8 | 1/1 | - | 3 / 3 | - | - |
| en-speech-kinds-then-badge | gpt-6-sol@none | 0 | 1 | 8/8 | 8/8 | 0/1 | - | 3 / 3 | - | - |
| en-speech-kinds-then-badge | gpt-6-sol@none | 1 | 1 | 8/8 | 8/8 | 1/1 | - | 3 / 3 | - | - |
| en-speech-misheard-article-and-fragment | claude-sonnet-5@none | 0 | 1 | 0/11 | 0/0 | 0/1 | - | 0 / 3 | - | Clients, Workshops, Cloud, Data, Security, Agile delivery, Audits, Pen testing, Training, Dashboards, Pipelines |
| en-speech-misheard-article-and-fragment | claude-sonnet-5@none | 1 | 1 | 1/11 | 10/11 | 0/1 | - | 4 / 3 | - | - |
| en-speech-misheard-article-and-fragment | gpt-6-sol@none | 0 | 1 | 11/11 | 11/11 | 1/1 | - | 3 / 3 | - | - |
| en-speech-misheard-article-and-fragment | gpt-6-sol@none | 1 | 1 | 11/11 | 11/11 | 1/1 | - | 3 / 3 | - | - |
| en-speech-misheard-article-in-list | claude-sonnet-5@none | 0 | 1 | 12/12 | 12/12 | 1/1 | - | 3 / 3 | - | - |
| en-speech-misheard-article-in-list | claude-sonnet-5@none | 1 | 1 | 0/12 | 0/0 | 0/1 | - | 0 / 3 | - | Workshops, Clients, Cloud, Data, Security, Dashboards, Pipelines, Agile delivery, Managed delivery, Audits, Pen testing, Training |
| en-speech-misheard-article-in-list | gpt-6-sol@none | 0 | 1 | 12/12 | 12/12 | 1/1 | - | 3 / 3 | - | - |
| en-speech-misheard-article-in-list | gpt-6-sol@none | 1 | 1 | 12/12 | 12/12 | 1/1 | - | 3 / 3 | - | - |
| en-speech-misheard-company-mid-sentence | claude-sonnet-5@none | 0 | 1 | 2/12 | 9/9 | 1/1 | - | 3 / 3 | Cloud data, Security data | Cloud, Data, Security |
| en-speech-misheard-company-mid-sentence | claude-sonnet-5@none | 1 | 1 | 8/12 | 12/12 | 1/1 | - | 3 / 3 | - | - |
| en-speech-misheard-company-mid-sentence | gpt-6-sol@none | 0 | 1 | 12/12 | 12/12 | 1/1 | - | 3 / 3 | - | - |
| en-speech-misheard-company-mid-sentence | gpt-6-sol@none | 1 | 1 | 12/12 | 12/12 | 1/1 | - | 3 / 3 | - | - |
| en-speech-misheard-title-in-list | claude-sonnet-5@none | 0 | 2 | 8/8 | 8/8 | - | - | 3 / 3 | - | - |
| en-speech-misheard-title-in-list | claude-sonnet-5@none | 1 | 2 | 8/8 | 8/8 | - | - | 3 / 3 | - | - |
| en-speech-misheard-title-in-list | gpt-6-sol@none | 0 | 2 | 8/8 | 8/8 | - | - | 3 / 3 | - | - |
| en-speech-misheard-title-in-list | gpt-6-sol@none | 1 | 2 | 8/8 | 8/8 | - | - | 3 / 3 | - | - |
| en-speech-narration-dcat-catalogs | claude-sonnet-5@none | 0 | 6 | 6/9 | 9/9 | 1/1 | - | 3 / 5 | Catalogued resource | - |
| en-speech-narration-dcat-catalogs | claude-sonnet-5@none | 1 | 6 | 6/9 | 9/9 | 1/1 | - | 3 / 5 | Catalogued resource | - |
| en-speech-narration-dcat-catalogs | gpt-6-sol@none | 0 | 6 | 9/9 | 9/9 | 1/1 | - | 5 / 5 | - | - |
| en-speech-narration-dcat-catalogs | gpt-6-sol@none | 1 | 6 | 9/9 | 9/9 | 1/1 | - | 5 / 5 | - | - |
| en-speech-narration-goodrelations-offerings | claude-sonnet-5@none | 0 | 7 | 13/13 | 13/13 | 1/1 | - | 3 / 3 | - | - |
| en-speech-narration-goodrelations-offerings | claude-sonnet-5@none | 1 | 7 | 11/13 | 13/13 | 1/1 | - | 3 / 3 | - | - |
| en-speech-narration-goodrelations-offerings | gpt-6-sol@none | 0 | 7 | 13/13 | 11/13 | 1/1 | - | 3 / 3 | - | - |
| en-speech-narration-goodrelations-offerings | gpt-6-sol@none | 1 | 7 | 13/13 | 11/13 | 1/1 | - | 3 / 3 | - | - |
| en-speech-narration-org-structure | claude-sonnet-5@none | 0 | 7 | 8/9 | 9/9 | 2/2 | - | 3 / 3 | - | - |
| en-speech-narration-org-structure | claude-sonnet-5@none | 1 | 7 | 8/9 | 7/8 | 1/2 | - | 3 / 3 | Member | Site |
| en-speech-narration-org-structure | gpt-6-sol@none | 0 | 7 | 9/9 | 9/9 | 1/2 | - | 3 / 3 | Member | - |
| en-speech-narration-org-structure | gpt-6-sol@none | 1 | 7 | 9/9 | 9/9 | 1/2 | - | 3 / 3 | - | - |
| en-speech-narration-prov-o-starting-points | claude-sonnet-5@none | 0 | 7 | 14/14 | 14/14 | 3/3 | - | 3 / 3 | - | - |
| en-speech-narration-prov-o-starting-points | claude-sonnet-5@none | 1 | 7 | 14/14 | 14/14 | 3/3 | - | 3 / 3 | - | - |
| en-speech-narration-prov-o-starting-points | gpt-6-sol@none | 0 | 7 | 14/14 | 14/14 | 3/3 | - | 3 / 3 | - | - |
| en-speech-narration-prov-o-starting-points | gpt-6-sol@none | 1 | 7 | 14/14 | 14/14 | 3/3 | - | 3 / 3 | - | - |
| en-speech-narration-ssn-observations | claude-sonnet-5@none | 0 | 7 | 12/12 | 12/12 | 2/3 | - | 3 / 3 | - | - |
| en-speech-narration-ssn-observations | claude-sonnet-5@none | 1 | 7 | 12/12 | 12/12 | 2/3 | - | 3 / 3 | - | - |
| en-speech-narration-ssn-observations | gpt-6-sol@none | 0 | 7 | 12/12 | 12/12 | 2/3 | - | 3 / 3 | - | - |
| en-speech-narration-ssn-observations | gpt-6-sol@none | 1 | 7 | 12/12 | 12/12 | 2/3 | - | 3 / 3 | - | - |
| en-speech-narration-valueflows-processes | claude-sonnet-5@none | 0 | 8 | 12/12 | 12/12 | 3/3 | - | 3 / 2 | Economic events, Economic event | - |
| en-speech-narration-valueflows-processes | claude-sonnet-5@none | 1 | 8 | 12/12 | 12/12 | 3/3 | - | 3 / 2 | Economic events, Economic event | - |
| en-speech-narration-valueflows-processes | gpt-6-sol@none | 0 | 8 | 12/12 | 12/12 | 3/3 | - | 3 / 2 | Economic events, Economic event | - |
| en-speech-narration-valueflows-processes | gpt-6-sol@none | 1 | 8 | 12/12 | 12/12 | 3/3 | - | 3 / 2 | Economic events, Economic event | - |
| en-speech-owner-adnoc-client | claude-sonnet-5@none | 0 | 1 | 10/10 | 10/10 | - | - | 4 / 4 | - | - |
| en-speech-owner-adnoc-client | claude-sonnet-5@none | 1 | 1 | 10/10 | 10/10 | - | - | 4 / 4 | - | - |
| en-speech-owner-adnoc-client | gpt-6-sol@none | 0 | 1 | 10/10 | 10/10 | - | - | 4 / 4 | - | - |
| en-speech-owner-adnoc-client | gpt-6-sol@none | 1 | 1 | 10/10 | 10/10 | - | - | 4 / 4 | - | - |
| en-speech-owner-financial-services | claude-sonnet-5@none | 0 | 6 | 8/8 | 8/8 | 5/5 | 1/2 | 5 / 4 | - | - |
| en-speech-owner-financial-services | claude-sonnet-5@none | 1 | 6 | 8/8 | 8/8 | 5/5 | 2/2 | 5 / 4 | - | - |
| en-speech-owner-financial-services | gpt-6-sol@none | 0 | 6 | 8/8 | 8/8 | 5/5 | 2/2 | 5 / 4 | - | - |
| en-speech-owner-financial-services | gpt-6-sol@none | 1 | 6 | 2/8 | 3/5 | 3/5 | 0/2 | 3 / 4 | - | Managed services, ADNOC, Subsidiaries |
| en-speech-owner-live-amdaris | claude-sonnet-5@none | 0 | 3 | 7/7 | 7/7 | 1/1 | - | 4 / 4 | - | - |
| en-speech-owner-live-amdaris | claude-sonnet-5@none | 1 | 3 | 2/7 | 5/5 | 0/1 | - | 3 / 4 | - | Services, Customers |
| en-speech-owner-live-amdaris | gpt-6-sol@none | 0 | 3 | 7/7 | 7/7 | 1/1 | - | 4 / 4 | - | - |
| en-speech-owner-live-amdaris | gpt-6-sol@none | 1 | 3 | 0/7 | 4/5 | 0/1 | - | 2 / 4 | - | Consultants, Support services |
| en-speech-owner-live-employees | claude-sonnet-5@none | 0 | 3 | 7/7 | 7/7 | 2/2 | - | 4 / 4 | - | - |
| en-speech-owner-live-employees | claude-sonnet-5@none | 1 | 3 | 7/7 | 6/7 | 1/2 | - | 4 / 4 | - | - |
| en-speech-owner-live-employees | gpt-6-sol@none | 0 | 3 | 7/7 | 7/7 | 2/2 | - | 4 / 4 | - | - |
| en-speech-owner-live-employees | gpt-6-sol@none | 1 | 3 | 0/7 | 0/0 | 0/2 | - | 0 / 4 | - | Consultants, Sales, Services, Customers, AI, Data, Apps |
| en-speech-owner-live-inside-sales | claude-sonnet-5@none | 0 | 1 | 2/2 | 2/2 | - | - | 2 / 2 | - | - |
| en-speech-owner-live-inside-sales | claude-sonnet-5@none | 1 | 1 | 2/2 | 2/2 | - | - | 2 / 2 | - | - |
| en-speech-owner-live-inside-sales | gpt-6-sol@none | 0 | 1 | 2/2 | 0/2 | - | - | 2 / 2 | - | - |
| en-speech-owner-live-inside-sales | gpt-6-sol@none | 1 | 1 | 0/2 | 0/0 | - | - | 0 / 2 | - | Software licenses, Services |
| en-speech-owner-live-skills | claude-sonnet-5@none | 0 | 2 | 8/8 | 8/8 | 1/1 | - | 3 / 3 | - | - |
| en-speech-owner-live-skills | claude-sonnet-5@none | 1 | 2 | 8/8 | 8/8 | 1/1 | - | 3 / 3 | - | - |
| en-speech-owner-live-skills | gpt-6-sol@none | 0 | 2 | 8/8 | 8/8 | 1/1 | - | 3 / 3 | - | - |
| en-speech-owner-live-skills | gpt-6-sol@none | 1 | 2 | 8/8 | 8/8 | 1/1 | - | 3 / 3 | - | - |
| en-speech-product-structure | claude-sonnet-5@none | 0 | 1 | 7/7 | 7/7 | - | - | 5 / 5 | - | - |
| en-speech-product-structure | claude-sonnet-5@none | 1 | 1 | 7/7 | 7/7 | - | - | 5 / 5 | - | - |
| en-speech-product-structure | gpt-6-sol@none | 0 | 1 | 7/7 | 7/7 | - | - | 5 / 5 | - | - |
| en-speech-product-structure | gpt-6-sol@none | 1 | 1 | 7/7 | 7/7 | - | - | 5 / 5 | - | - |
| en-speech-question-aside | claude-sonnet-5@none | 0 | 1 | 3/3 | 3/3 | - | - | 2 / 2 | - | - |
| en-speech-question-aside | claude-sonnet-5@none | 1 | 1 | 3/3 | 3/3 | - | - | 2 / 2 | - | - |
| en-speech-question-aside | gpt-6-sol@none | 0 | 1 | 3/3 | 3/3 | - | - | 2 / 2 | - | - |
| en-speech-question-aside | gpt-6-sol@none | 1 | 1 | 3/3 | 3/3 | - | - | 2 / 2 | - | - |
| en-speech-recording-billing-drilldown | claude-sonnet-5@none | 0 | 6 | 4/8 | 7/7 | 4/5 | 2/2 | 3 / 4 | - | Clients |
| en-speech-recording-billing-drilldown | claude-sonnet-5@none | 1 | 6 | 7/8 | 7/7 | 4/5 | 2/2 | 5 / 4 | - | Clients |
| en-speech-recording-billing-drilldown | gpt-6-sol@none | 0 | 6 | 8/8 | 8/8 | 5/5 | 2/2 | 5 / 4 | - | - |
| en-speech-recording-billing-drilldown | gpt-6-sol@none | 1 | 6 | 8/8 | 8/8 | 5/5 | 2/2 | 5 / 4 | - | - |
| en-speech-recording-correction | claude-sonnet-5@none | 0 | 4 | 4/4 | 4/4 | - | - | 3 / 3 | Travel claims | - |
| en-speech-recording-correction | claude-sonnet-5@none | 1 | 4 | 4/4 | 4/4 | - | - | 3 / 3 | Travel claims | - |
| en-speech-recording-correction | gpt-6-sol@none | 0 | 4 | 4/4 | 4/4 | - | - | 3 / 3 | Travel claims | - |
| en-speech-recording-correction | gpt-6-sol@none | 1 | 4 | 4/4 | 4/4 | - | - | 3 / 3 | Travel claims | - |
| en-speech-recording-depot | claude-sonnet-5@none | 0 | 4 | 6/6 | 6/6 | - | - | 4 / 4 | - | - |
| en-speech-recording-depot | claude-sonnet-5@none | 1 | 4 | 6/6 | 6/6 | - | - | 4 / 4 | - | - |
| en-speech-recording-depot | gpt-6-sol@none | 0 | 4 | 6/6 | 6/6 | - | - | 4 / 4 | - | - |
| en-speech-recording-depot | gpt-6-sol@none | 1 | 4 | 6/6 | 6/6 | - | - | 4 / 4 | - | - |
| en-speech-recording-under-each | claude-sonnet-5@none | 0 | 6 | 9/11 | 9/9 | - | - | 3 / 3 | - | Plants, Cellar |
| en-speech-recording-under-each | claude-sonnet-5@none | 1 | 6 | 9/11 | 9/9 | - | - | 3 / 3 | - | Plants, Cellar |
| en-speech-recording-under-each | gpt-6-sol@none | 0 | 6 | 11/11 | 11/11 | - | - | 4 / 3 | - | - |
| en-speech-recording-under-each | gpt-6-sol@none | 1 | 6 | 10/11 | 10/10 | - | - | 3 / 3 | - | Plants |
| en-speech-retail-monologue | claude-sonnet-5@none | 0 | 1 | 0/33 | 0/0 | - | - | 0 / 5 | - | Stores, Online shop, Formats, Flagship stores, High street stores, Outlet stores, Store manager, Stockroom, Distribution centre, Inbound, Outbound, Receiving, Put-away, Quality sampling, Picking, Packing, Dispatch, Carrier, Returns portal, Return label, Loyalty programme, Tiers, Silver, Gold, Platinum, Free delivery, Buying and merchandising, Collections, Product ranges, Styles, Sizes, Colours, Customers |
| en-speech-retail-monologue | claude-sonnet-5@none | 1 | 1 | 0/33 | 0/0 | - | - | 0 / 5 | - | Stores, Online shop, Formats, Flagship stores, High street stores, Outlet stores, Store manager, Stockroom, Distribution centre, Inbound, Outbound, Receiving, Put-away, Quality sampling, Picking, Packing, Dispatch, Carrier, Returns portal, Return label, Loyalty programme, Tiers, Silver, Gold, Platinum, Free delivery, Buying and merchandising, Collections, Product ranges, Styles, Sizes, Colours, Customers |
| en-speech-retail-monologue | gpt-6-sol@none | 0 | 1 | 23/33 | 30/33 | - | - | 8 / 5 | - | - |
| en-speech-retail-monologue | gpt-6-sol@none | 1 | 1 | 22/33 | 30/32 | - | - | 8 / 5 | - | Formats |
| en-speech-run-on-they | claude-sonnet-5@none | 0 | 1 | 4/4 | 4/4 | - | - | 3 / 3 | - | - |
| en-speech-run-on-they | claude-sonnet-5@none | 1 | 1 | 0/4 | 0/0 | - | - | 0 / 3 | - | Warehouses, Dock, Yard, Trailer slots |
| en-speech-run-on-they | gpt-6-sol@none | 0 | 1 | 4/4 | 4/4 | - | - | 3 / 3 | - | - |
| en-speech-run-on-they | gpt-6-sol@none | 1 | 1 | 4/4 | 4/4 | - | - | 3 / 3 | Logistics company | - |
| en-speech-serves-word-order | claude-sonnet-5@none | 0 | 1 | 11/11 | 4/11 | 0/1 | - | 4 / 3 | - | - |
| en-speech-serves-word-order | claude-sonnet-5@none | 1 | 1 | 11/11 | 4/11 | 0/1 | - | 4 / 3 | - | - |
| en-speech-serves-word-order | gpt-6-sol@none | 0 | 1 | 11/11 | 11/11 | 0/1 | - | 4 / 3 | - | - |
| en-speech-serves-word-order | gpt-6-sol@none | 1 | 1 | 11/11 | 11/11 | 0/1 | - | 4 / 3 | - | - |
| en-speech-these-policies | claude-sonnet-5@none | 0 | 1 | 4/4 | 4/4 | - | - | 2 / 2 | - | - |
| en-speech-these-policies | claude-sonnet-5@none | 1 | 1 | 4/4 | 4/4 | - | - | 2 / 2 | - | - |
| en-speech-these-policies | gpt-6-sol@none | 0 | 1 | 1/4 | 1/1 | - | - | 1 / 2 | - | Home, Motor, Travel |
| en-speech-these-policies | gpt-6-sol@none | 1 | 1 | 1/4 | 1/1 | - | - | 1 / 2 | - | Home, Motor, Travel |
| fr-speech-chaine-banque | claude-sonnet-5@none | 0 | 1 | 6/6 | 4/6 | - | - | 5 / 5 | - | - |
| fr-speech-chaine-banque | claude-sonnet-5@none | 1 | 1 | 6/6 | 4/6 | - | - | 5 / 5 | - | - |
| fr-speech-chaine-banque | gpt-6-sol@none | 0 | 1 | 6/6 | 6/6 | - | - | 5 / 5 | - | - |
| fr-speech-chaine-banque | gpt-6-sol@none | 1 | 1 | 6/6 | 6/6 | - | - | 5 / 5 | - | - |
| fr-speech-enregistrement-atelier | claude-sonnet-5@none | 0 | 3 | 3/4 | 3/3 | - | - | 2 / 3 | - | Robots |
| fr-speech-enregistrement-atelier | claude-sonnet-5@none | 1 | 3 | 3/4 | 3/3 | - | - | 2 / 3 | - | Robots |
| fr-speech-enregistrement-atelier | gpt-6-sol@none | 0 | 3 | 4/4 | 4/4 | - | - | 3 / 3 | - | - |
| fr-speech-enregistrement-atelier | gpt-6-sol@none | 1 | 3 | 4/4 | 4/4 | - | - | 3 / 3 | - | - |
| fr-speech-est-un-type-de | claude-sonnet-5@none | 0 | 1 | 4/4 | 4/4 | - | - | 2 / 2 | - | - |
| fr-speech-est-un-type-de | claude-sonnet-5@none | 1 | 1 | 4/4 | 4/4 | - | - | 2 / 2 | - | - |
| fr-speech-est-un-type-de | gpt-6-sol@none | 0 | 1 | 4/4 | 4/4 | - | - | 2 / 2 | - | - |
| fr-speech-est-un-type-de | gpt-6-sol@none | 1 | 1 | 4/4 | 4/4 | - | - | 2 / 2 | - | - |
| fr-speech-fournisseur-division | claude-sonnet-5@none | 0 | 1 | 6/6 | 6/6 | - | - | 3 / 3 | - | - |
| fr-speech-fournisseur-division | claude-sonnet-5@none | 1 | 1 | 6/6 | 6/6 | - | - | 3 / 3 | - | - |
| fr-speech-fournisseur-division | gpt-6-sol@none | 0 | 1 | 6/6 | 6/6 | - | - | 3 / 3 | - | - |
| fr-speech-fournisseur-division | gpt-6-sol@none | 1 | 1 | 6/6 | 6/6 | - | - | 3 / 3 | - | - |
| fr-speech-ils-elle | claude-sonnet-5@none | 0 | 1 | 4/4 | 4/4 | - | - | 3 / 3 | - | - |
| fr-speech-ils-elle | claude-sonnet-5@none | 1 | 1 | 4/4 | 4/4 | - | - | 3 / 3 | - | - |
| fr-speech-ils-elle | gpt-6-sol@none | 0 | 1 | 4/4 | 4/4 | - | - | 3 / 3 | - | - |
| fr-speech-ils-elle | gpt-6-sol@none | 1 | 1 | 4/4 | 4/4 | - | - | 3 / 3 | - | - |
| fr-speech-inter-domaines-sla | claude-sonnet-5@none | 0 | 1 | 0/2 | 2/2 | 0/1 | - | 2 / 3 | - | - |
| fr-speech-inter-domaines-sla | claude-sonnet-5@none | 1 | 1 | 0/2 | 2/2 | 0/1 | - | 2 / 3 | - | - |
| fr-speech-inter-domaines-sla | gpt-6-sol@none | 0 | 1 | 2/2 | 2/2 | 1/1 | - | 3 / 3 | - | - |
| fr-speech-inter-domaines-sla | gpt-6-sol@none | 1 | 1 | 2/2 | 2/2 | 1/1 | - | 3 / 3 | - | - |
| fr-speech-offres-quatre-niveaux | claude-sonnet-5@none | 0 | 1 | 5/5 | 5/5 | - | - | 4 / 4 | - | - |
| fr-speech-offres-quatre-niveaux | claude-sonnet-5@none | 1 | 1 | 5/5 | 5/5 | - | - | 4 / 4 | - | - |
| fr-speech-offres-quatre-niveaux | gpt-6-sol@none | 0 | 1 | 5/5 | 2/5 | - | - | 4 / 4 | - | - |
| fr-speech-offres-quatre-niveaux | gpt-6-sol@none | 1 | 1 | 5/5 | 5/5 | - | - | 4 / 4 | - | - |
| fr-speech-urgences-correction | claude-sonnet-5@none | 0 | 1 | 4/4 | 2/4 | - | - | 3 / 3 | - | - |
| fr-speech-urgences-correction | claude-sonnet-5@none | 1 | 1 | 4/4 | 2/4 | - | - | 3 / 3 | - | - |
| fr-speech-urgences-correction | gpt-6-sol@none | 0 | 1 | 4/4 | 2/4 | - | - | 3 / 3 | - | - |
| fr-speech-urgences-correction | gpt-6-sol@none | 1 | 1 | 4/4 | 2/4 | - | - | 3 / 3 | - | - |

### Finals Timing Breakdown For claude-sonnet-5@none

Milliseconds per stage over every parse of the run. `parse` is the request: `view` loads the ontology, `source` applies the gates and charges, `grammar` runs the rules, `model` is the whole model step, `drafts` builds the drafts and `turns` stores the session turns. `extraction` is the model step: `budget` and `reserve` check and reserve the budgets, `candidates`, `examples` and `context` build the prompt, `provider` is the whole model call and `provider_first_token` its time to the first answer fragment when streamed, `interpret` validates, grounds and maps the answer, `settle` records the cost; `harness` `gate` is the time a call waited for the harness's own concurrency gate, which the pipeline's `provider` stage includes. Token counts are per call.

| Clock | Stage | Parses | p50 | p90 | Max |
|---|---|---|---|---|---|
| harness | gate | 186 | 8354 | 13810 | 18833 |
| extraction | budget | 181 | 5 | 9 | 23 |
| extraction | candidates | 181 | 0 | 1 | 7 |
| extraction | examples | 181 | 2 | 3 | 13 |
| extraction | learning | 181 | 0 | 0 | 1 |
| extraction | context | 181 | 0 | 1 | 5 |
| extraction | reserve | 181 | 5 | 8 | 182 |
| extraction | provider | 181 | 11933 | 19620 | 44929 |
| extraction | interpret | 181 | 4 | 23 | 80 |
| extraction | settle | 181 | 13 | 26 | 159 |
| extraction | total | 181 | 11957 | 19662 | 44987 |
| extraction | input_tokens | 181 | 13702 | 14004 | 14360 |
| extraction | output_tokens | 181 | 334 | 771 | 2038 |
| parse | view | 181 | 18 | 36 | 123 |
| parse | source | 181 | 5 | 10 | 80 |
| parse | model | 181 | 11961 | 19668 | 44993 |
| parse | drafts | 181 | 0 | 0 | 10 |
| parse | turns | 181 | 9 | 22 | 132 |
| parse | learning | 181 | 0 | 0 | 2 |
| parse | total | 181 | 11988 | 19718 | 45038 |
| parse | grammar | 59 | 1 | 2 | 6 |

### Finals Timing Breakdown For gpt-6-sol@none

Milliseconds per stage over every parse of the run. `parse` is the request: `view` loads the ontology, `source` applies the gates and charges, `grammar` runs the rules, `model` is the whole model step, `drafts` builds the drafts and `turns` stores the session turns. `extraction` is the model step: `budget` and `reserve` check and reserve the budgets, `candidates`, `examples` and `context` build the prompt, `provider` is the whole model call and `provider_first_token` its time to the first answer fragment when streamed, `interpret` validates, grounds and maps the answer, `settle` records the cost; `harness` `gate` is the time a call waited for the harness's own concurrency gate, which the pipeline's `provider` stage includes. Token counts are per call.

| Clock | Stage | Parses | p50 | p90 | Max |
|---|---|---|---|---|---|
| harness | gate | 181 | 0 | 0 | 0 |
| extraction | budget | 181 | 5 | 15 | 47 |
| extraction | candidates | 181 | 1 | 1 | 8 |
| extraction | examples | 181 | 2 | 2 | 16 |
| extraction | learning | 181 | 0 | 0 | 0 |
| extraction | context | 181 | 0 | 1 | 7 |
| extraction | reserve | 181 | 5 | 13 | 35 |
| extraction | provider | 181 | 2037 | 3812 | 14278 |
| extraction | interpret | 181 | 4 | 21 | 903 |
| extraction | settle | 181 | 6 | 19 | 38 |
| extraction | total | 181 | 2062 | 3844 | 15239 |
| extraction | input_tokens | 181 | 8584 | 8832 | 9114 |
| extraction | output_tokens | 181 | 217 | 489 | 3017 |
| parse | view | 181 | 18 | 35 | 252 |
| parse | source | 181 | 5 | 12 | 182 |
| parse | model | 181 | 2068 | 3854 | 15263 |
| parse | drafts | 181 | 0 | 0 | 1 |
| parse | turns | 181 | 9 | 34 | 82 |
| parse | learning | 181 | 0 | 0 | 1 |
| parse | total | 181 | 2127 | 3971 | 15403 |
| parse | grammar | 59 | 1 | 2 | 3 |

## Cases

| Case | Origin | Kind | Expected concepts | Relations | Grounding ceiling |
|---|---|---|---|---|---|
| en-speech-owner-financial-services | dataset | speech | 8 | 5 | 100% |
| en-speech-owner-live-employees | dataset | speech | 7 | 2 | 100% |
| en-speech-owner-live-inside-sales | dataset | speech | 2 | 0 | 100% |
| en-speech-owner-live-amdaris | dataset | speech | 7 | 1 | 100% |
| en-speech-owner-live-skills | dataset | speech | 8 | 1 | 100% |
| en-speech-misheard-title-in-list | dataset | speech | 8 | 0 | 88% |
| en-speech-misheard-article-and-fragment | dataset | speech | 11 | 1 | 91% |
| en-speech-five-kinds-then-fragments | dataset | speech | 9 | 0 | 100% |
| en-speech-kinds-then-badge | dataset | speech | 8 | 1 | 100% |
| en-speech-misheard-article-in-list | dataset | speech | 12 | 1 | 92% |
| en-speech-misheard-company-mid-sentence | dataset | speech | 12 | 1 | 92% |
| en-speech-serves-word-order | dataset | speech | 11 | 1 | 100% |
| en-speech-demo-talk | dataset | speech | 0 | 0 | 100% |
| en-speech-narration-valueflows-processes | dataset | speech | 12 | 3 | 100% |
| en-speech-narration-org-structure | dataset | speech | 9 | 2 | 100% |
| en-speech-narration-ssn-observations | dataset | speech | 12 | 3 | 100% |
| en-speech-narration-goodrelations-offerings | dataset | speech | 13 | 1 | 100% |
| en-speech-narration-prov-o-starting-points | dataset | speech | 14 | 3 | 100% |
| en-speech-narration-dcat-catalogs | dataset | speech | 9 | 1 | 100% |
| en-speech-recording-billing-drilldown | dataset | speech | 8 | 5 | 100% |
| en-speech-recording-under-each | dataset | speech | 11 | 0 | 100% |
| en-text-adr-owner-sentences | dataset | text | 4 | 0 | 100% |
| en-text-grouping-offerings | dataset | text | 4 | 0 | 100% |
| en-text-grouping-product-lines | dataset | text | 5 | 0 | 100% |
| en-text-descriptive-regions | dataset | text | 3 | 0 | 100% |
| en-text-descriptive-count-mismatch | dataset | text | 3 | 0 | 100% |
| en-text-reuse-production-line | dataset | text | 2 | 0 | 100% |
| en-text-already-known-then-new | dataset | text | 1 | 0 | 100% |
| en-text-already-known-only | dataset | text | 0 | 0 | 100% |
| en-text-is-a-existing-parent | dataset | text | 2 | 0 | 100% |
| en-text-is-a-new-parent | dataset | text | 3 | 0 | 100% |
| en-text-cross-domain-quality-finance | dataset | text | 0 | 2 | 100% |
| en-text-cross-domain-order-flow | dataset | text | 0 | 2 | 100% |
| en-text-chain-five-levels | dataset | text | 5 | 0 | 100% |
| en-text-chain-six-levels | dataset | text | 6 | 0 | 100% |
| en-text-back-reference-they-it | dataset | text | 4 | 0 | 100% |
| en-text-back-reference-those | dataset | text | 2 | 0 | 100% |
| en-text-verb-variety | dataset | text | 3 | 0 | 100% |
| en-text-descriptive-topics | dataset | text | 2 | 0 | 100% |
| en-text-grouping-channels | dataset | text | 4 | 0 | 100% |
| en-text-grouping-then-descriptive | dataset | text | 6 | 0 | 100% |
| en-text-reuse-and-cross-link | dataset | text | 2 | 1 | 100% |
| en-text-plural-reuse-passive | dataset | text | 1 | 0 | 100% |
| en-text-descriptive-regions-minimal-pair | dataset | text | 3 | 0 | 100% |
| en-text-chain-across-turns | dataset | text | 6 | 0 | 100% |
| en-text-correction-typed | dataset | text | 2 | 0 | 100% |
| en-text-owner-live-sales-steps | dataset | text | 10 | 9 | 100% |
| en-text-owner-live-long-steps | dataset | text | 7 | 6 | 100% |
| en-speech-adr-owner-spoken | dataset | speech | 4 | 0 | 100% |
| en-speech-correction-lines | dataset | speech | 5 | 0 | 100% |
| en-speech-run-on-they | dataset | speech | 4 | 0 | 100% |
| en-speech-grouping-offerings | dataset | speech | 6 | 0 | 100% |
| en-speech-chain-bank | dataset | speech | 6 | 0 | 100% |
| en-speech-correction-i-meant | dataset | speech | 4 | 0 | 100% |
| en-speech-question-aside | dataset | speech | 3 | 0 | 100% |
| en-speech-grouping-count-corrected | dataset | speech | 4 | 0 | 100% |
| en-speech-is-a-elliptical | dataset | speech | 4 | 0 | 100% |
| en-speech-cross-domain-it | dataset | speech | 0 | 2 | 100% |
| en-speech-chain-seven-levels | dataset | speech | 11 | 0 | 100% |
| en-speech-it-relations | dataset | speech | 0 | 2 | 100% |
| en-speech-false-starts | dataset | speech | 3 | 0 | 100% |
| en-speech-these-policies | dataset | speech | 4 | 0 | 100% |
| en-speech-grouping-teams-corrected | dataset | speech | 4 | 0 | 100% |
| en-speech-product-structure | dataset | speech | 7 | 0 | 100% |
| en-speech-cross-domain-payroll | dataset | speech | 1 | 2 | 100% |
| en-speech-hesitation-month-end | dataset | speech | 3 | 0 | 100% |
| en-speech-fibre-order | dataset | speech | 5 | 0 | 100% |
| en-speech-retail-monologue | dataset | speech | 33 | 0 | 100% |
| fr-text-adr-deux-phrases | dataset | text | 4 | 0 | 100% |
| fr-text-regroupement-offres | dataset | text | 4 | 0 | 100% |
| fr-text-regions-ecart-compte | dataset | text | 3 | 0 | 100% |
| fr-text-est-un-type-de | dataset | text | 2 | 0 | 100% |
| fr-text-chaine-six-niveaux | dataset | text | 6 | 0 | 100% |
| fr-text-reutilisation-ligne | dataset | text | 2 | 0 | 100% |
| fr-text-deja-connu | dataset | text | 2 | 0 | 100% |
| fr-text-inter-domaines | dataset | text | 0 | 2 | 100% |
| fr-text-marques-ecart-compte | dataset | text | 4 | 0 | 100% |
| fr-speech-urgences-correction | dataset | speech | 4 | 0 | 100% |
| fr-speech-offres-quatre-niveaux | dataset | speech | 5 | 0 | 100% |
| fr-speech-chaine-banque | dataset | speech | 6 | 0 | 100% |
| fr-speech-ils-elle | dataset | speech | 4 | 0 | 100% |
| fr-speech-est-un-type-de | dataset | speech | 4 | 0 | 100% |
| fr-speech-inter-domaines-sla | dataset | speech | 2 | 1 | 100% |
| en-text-owner-adnoc-client | dataset | text | 10 | 0 | 100% |
| en-speech-owner-adnoc-client | dataset | speech | 10 | 0 | 100% |
| en-text-role-customer-of | dataset | text | 2 | 0 | 100% |
| en-text-role-partner-and-supplier | dataset | text | 4 | 0 | 100% |
| en-text-role-vendor-existing-that | dataset | text | 3 | 0 | 100% |
| en-text-subsidiary-which-object | dataset | text | 3 | 0 | 100% |
| en-text-division-rnd-that | dataset | text | 4 | 0 | 100% |
| en-speech-customer-divisions-correction | dataset | speech | 6 | 0 | 100% |
| en-text-partner-att-that | dataset | text | 4 | 0 | 100% |
| en-text-supplier-e-commerce | dataset | text | 3 | 0 | 100% |
| en-speech-customer-also-supplier | dataset | speech | 5 | 0 | 100% |
| en-text-client-subsidiaries-existing | dataset | text | 4 | 0 | 100% |
| fr-text-client-filiales-qui | dataset | text | 6 | 0 | 100% |
| fr-speech-fournisseur-division | dataset | speech | 6 | 0 | 100% |
| fr-text-partenaire-sa-e-commerce | dataset | text | 3 | 0 | 100% |
| en-speech-recording-depot | dataset | speech | 6 | 0 | 100% |
| en-speech-recording-correction | dataset | speech | 4 | 0 | 100% |
| fr-speech-enregistrement-atelier | dataset | speech | 4 | 0 | 100% |
