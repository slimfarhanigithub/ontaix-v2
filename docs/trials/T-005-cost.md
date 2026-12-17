# Trial T-005: The Monthly Cost of Dev, Test and Production

Question (trial T-005): what do dev, test and production cost per month as designed? The answer replaces assumption A-006 at gate W0.

Every figure in this document is an **estimate**, not a measurement (decision D-093), except the lines marked **measured**, which are read from the subscription's cost data. Prices are public list prices, pay-as-you-go, without reservation, savings plan or the sponsorship credit of the subscription.

## Summary

| Item | Cap (delivery plan section 7) | Estimate | Above the cap? |
|---|---|---|---|
| Cloud, dev and test | EUR 1,200 a month | EUR 450 a month for V2 dev (range EUR 245 to 660), EUR 0 for test; EUR 685 (448 and 235) while v1's dev environment still runs beside it | No |
| Language models, speech and OCR for development and evaluations | EUR 1,500 a month | EUR 645 a month in steady state (range EUR 320 to 1,460); EUR 1,010 in the month of trial T-006 | No; the high end of the range comes within EUR 40 of the cap |
| Cloud, production (from W7) | EUR 1,800 a month | EUR 1,015 a month for the infrastructure; EUR 1,155 with an assumed pilot's model use | No |
| GitHub | Not in the caps | USD 0 on GitHub Free, if the minutes estimate of the pipelines holds (1,870 of 2,000 minutes) | Not applicable; the margin is small |

No estimate is above its cap. The weekly cost report compares each with what the subscription actually spends, from the first week of V2 dev.

## Sources and Method

- **Azure prices**: the public Azure Retail Prices API, read on 2026-12-17 between 16:40 and 17:10 CET, no sign-in, currency EUR. Base query: `https://prices.azure.com/api/retail/prices?api-version=2023-01-01-preview&currencyCode='EUR'&$filter=<filter>`. Filters used, each with `armRegionName eq 'francecentral'` unless stated: `serviceName eq 'Virtual Machines' and armSkuName eq 'Standard_D4s_v5' and priceType eq 'Consumption'`; `serviceName eq 'Azure Kubernetes Service'`; `serviceName eq 'Azure Database for PostgreSQL' and priceType eq 'Consumption'`; `serviceName eq 'Container Registry'`; `serviceName eq 'Storage' and productName eq 'Premium SSD Managed Disks'`; `serviceName eq 'Storage' and productName eq 'Blob Storage' and skuName eq 'Hot LRS'`; `serviceName eq 'Virtual Network'`; `serviceName eq 'Load Balancer'` (no region: the Standard meters are listed under Global); `serviceName eq 'NAT Gateway'` (no region, Global); `serviceName eq 'Log Analytics'`; `serviceName eq 'Key Vault'`; `serviceName eq 'Azure DNS'` (no region); `serviceName eq 'Bandwidth'`; `serviceName eq 'Email'`; `serviceName eq 'Foundry Models'`; `serviceName eq 'Foundry Tools'`.
- **Claude models on Foundry** are billed through Azure Marketplace at Anthropic's list prices and are not in the Retail Prices API. List prices used, in USD per million tokens (input / output): Claude Fable 5.1 10 / 50, Claude Sonnet 5.5 2 / 10, Claude Sonnet 5 2 / 10; source: Anthropic's published model pricing, as cached on 2026-11-03.
- **USD to EUR**: 0.9115, the ratio of the same meter in both currencies in the Retail Prices API on 2026-12-17 (Standard_D4s_v5, Linux, France Central: USD 0.224 and EUR 0.204184 an hour).
- **Design**: architecture section 13 and the Terraform of `infra/terraform/azure` with `env/dev.tfvars`. A month is 730 hours.
- **GitHub**: `https://github.com/pricing` and `https://docs.github.com/en/billing/concepts/product-billing/github-actions`, read on 2026-12-17.
- **Cost to date**: the Cost Management query API of the subscription, read-only, on 2026-12-17, grouped by resource group and month.

## Unit Prices (Retail Prices API, 2026-12-17, EUR)

| Meter | Price |
|---|---|
| Virtual machine Standard_D4s_v5, Linux | 0.204184 an hour |
| Kubernetes Service, Free tier control plane | 0 |
| Kubernetes Service, Standard tier (uptime SLA) | 0.091154 an hour |
| Premium SSD P6 (64 GiB), the node OS disk | 11.257372 a month |
| PostgreSQL flexible server, Burstable B2s | 0.069277 an hour |
| PostgreSQL flexible server, General Purpose Ddsv5, 2 vCores | 0.187776 an hour |
| PostgreSQL storage | 0.121234 per GB a month |
| PostgreSQL backup storage beyond the free amount | 0.091154 per GB a month |
| Container Registry Basic / Standard | 0.151862 / 0.60763 a day |
| Standard public IPv4, static | 0.004558 an hour |
| Load Balancer Standard, first five rules | 0.022788 an hour |
| NAT Gateway | 0.041019 an hour, plus 0.041019 per GB processed |
| Log Analytics ingestion, after 5 GB a month free | 2.515838 per GB |
| Key Vault operations | 0.027346 per 10,000 |
| Private DNS zone | 0.455768 a month |
| Blob storage, Hot LRS | 0.017501 per GB a month |
| Data transfer out, first 100 GB | 0 |
| Email sent (Communication Services) | 0.000228 per email |
| gpt-6-sol, Data Zone Standard (EU), input / cached input / output | 2.187685 / 0.218769 / 10.938426 per million tokens |
| text-embedding-3-large, Data Zone | 0.00013 per thousand tokens |
| Speech to text, standard | 0.911535 an hour of audio |
| Document Intelligence Read (OCR), first tier | 1.367303 per thousand pages |

## Dev Environment

As in `infra/terraform/azure` with `env/dev.tfvars`, plus the NAT gateway that architecture section 13 adds for a static outbound address. The node count is the main uncertainty: V2 adds the worker, the data plane, Trino and one engine per organization to what v1's single node runs, so the central case assumes two nodes on average.

| Item | Assumption | Estimate (EUR a month) |
|---|---|---|
| Kubernetes control plane | Free tier | 0 |
| Nodes, Standard_D4s_v5 | 2 on average (autoscaler 1 to 3) | 298.11 |
| Node OS disks, P6 | 2 | 22.51 |
| Load Balancer Standard | Up to five rules | 16.64 |
| Public IPs | Ingress and cluster outbound | 6.65 |
| PostgreSQL, B2s, 32 GB | Backup within the free amount (7 days) | 54.45 |
| Container Registry Basic | Within its included storage | 4.62 |
| Key Vault | About 100,000 operations | 0.30 |
| Log Analytics | 10 GB a month, 5 GB free | 12.58 |
| Private DNS zone | One | 0.46 |
| NAT gateway | 10 GB processed | 30.35 |
| Storage accounts | State and object store, 20 GB with operations | 1.40 |
| Email | 1,000 emails | 0.23 |
| **Total** | | **448.30** |

Range: EUR 245 with one node, 5 GB of logs and no NAT gateway; EUR 659 with three nodes, 30 GB of logs and the NAT gateway. The low end matches what v1's environment of the same shape costs (cost to date, below).

Speech, OCR and model use of dev are counted under language models, below.

## Test

The test environment is ephemeral in CI (architecture section 13): the pull request, nightly and gate pipelines start PostgreSQL and the stack on GitHub's runners and use no Azure resource. Estimate: **EUR 0 a month on Azure**. Its cost is in Actions minutes (GitHub, below). The evaluations that call a model are counted under language models.

## Production (From W7)

Production is not yet in Terraform. Architecture section 13 asks for a separate network, database, secret store and identities, point-in-time restore and the NAT gateway. Sizing assumed for one pilot client:

| Item | Assumption | Estimate (EUR a month) |
|---|---|---|
| Kubernetes control plane | Standard tier, uptime SLA | 66.54 |
| Nodes, Standard_D4s_v5 | 3, one per zone | 447.16 |
| Node OS disks, P6 | 3 | 33.77 |
| PostgreSQL, General Purpose D2ds_v5 | Zone-redundant high availability (compute twice) | 274.16 |
| PostgreSQL storage | 128 GB, twice for the standby | 31.04 |
| PostgreSQL backup | 35-day point-in-time restore, 64 GB beyond the free amount | 5.83 |
| Container Registry Standard | | 18.48 |
| Load Balancer Standard, public IPs | As dev | 23.29 |
| NAT gateway | 50 GB processed | 31.99 |
| Log Analytics | 30 GB a month, no free amount counted | 75.48 |
| Key Vault, private DNS zone, object store, email | Object store 100 GB with versioning | 5.71 |
| **Total infrastructure** | | **1,013.45** |
| Model use of the pilot | Assumed 30 million input and 6 million output tokens of gpt-6-sol, 10 hours of speech | 140.00 |
| **Total with the pilot's model use** | | **1,153.83** |

Not included: the optional VPN gateway (architecture section 13), a second region, reservations (a one-year reservation of the nodes would lower the largest line).

## Language Models, Speech and OCR for Development and Evaluations

The evaluations of test plan section 5 run every night that `main` changed and at every gate. Their size is an assumption until the gold sets exist: about 600 model calls a run, 8,000 input and 1,500 output tokens a call on average.

| Item | Assumption | Estimate (EUR a month) |
|---|---|---|
| Evaluations, gpt-6-sol Data Zone | 24 runs (22 nights, 2 gate runs) of 4.8 million input and 0.9 million output tokens: EUR 20.35 a run | 488.29 |
| Development, end-to-end and proof runs, gpt-6-sol | 20 million input, 4 million output tokens | 87.51 |
| Embeddings, text-embedding-3-large Data Zone | 50 million tokens | 6.50 |
| Teach extraction, Claude Sonnet 5.5 on Foundry | 10 million input, 2 million output tokens (USD 40) | 36.46 |
| Speech to text | 20 hours of audio, trial T-003 included | 18.23 |
| OCR, Document Intelligence Read | 5,000 pages | 6.84 |
| **Total, steady state** | | **643.83** |
| Trial T-006, once in W0 | Three runs each of Claude Fable 5.1 (EUR 84.77 a run), Claude Sonnet 5.5 (EUR 16.95) and gpt-6-sol (EUR 20.35) on the capture and digest sets | 366.21 |
| **Total in the month of trial T-006** | | **1,010.04** |

Range: EUR 320 a month while the evaluations are a third of their final size (W0 to W2); EUR 1,460 if the evaluation runs are twice as large and run all 30 nights and both gates. The high case comes within EUR 40 of the cap: the weekly cost report watches this line first, and cached input (EUR 0.218769 per million tokens instead of 2.187685) is the first lever.

Not included: the coding agent that builds the product, outside these caps by assumption A-037.

## GitHub

| Plan | Price | Actions on private repositories | Rulesets on private repositories |
|---|---|---|---|
| Free | 0 | 2,000 minutes a month (USD 12 of included use) | No (public repositories only) |
| Team | USD 4 per user a month | 3,000 minutes a month | Yes |
| Enterprise | USD 21 per user a month | 50,000 minutes a month | Yes |

Minutes beyond the included use cost USD 0.006 a minute on a standard Linux runner, once a payment method is on file; without one, jobs stop when the included use is spent. Public repositories do not use the included minutes. Sources: the GitHub pages above, read on 2026-12-17.

Minutes estimate of the pipelines, per month. Job durations are measured on Ontaix v1's runs of the same jobs (November 2026); each job is assumed billed in whole minutes, rounded up.

| Pipeline | Assumption | Minutes |
|---|---|---|
| Pull request (`ci.yml`) | 60 pull requests, each run twice; per run 2 (documents only), 5 (Studio), 9 (API) or 12 (API, Studio and contracts) minutes, mixed 30, 35, 25 and 10 percent: 5.8 on average | 696 |
| Screenshot suite on demand (`screens` label) | 8 runs of 4 shards, 22 minutes each | 176 |
| Nightly (`nightly.yml`) | 22 nights with a change of `main`, 38 minutes each; 8 skipped nights, 1 minute each | 844 |
| Gate (`gate.yml`) | 2 runs, 40 minutes each | 80 |
| Infrastructure (`infra.yml`) | 4 pull requests (4 minutes) and 4 applies (3 minutes) | 28 |
| Deployment (`deploy.yml`) | 4 runs, 11 minutes each (measured on v1) | 44 |
| **Total** | | **1,868 of 2,000** |

The margin is 132 minutes, 7 percent. If the rate of pull requests is higher, each further run costs about 6 minutes; 500 minutes beyond the allowance cost USD 3 on the Free plan with a payment method, and the Team plan (USD 4 a month for one user) gives 3,000 minutes and the rulesets that log entry L-005 lacks.

## Cost to Date (Measured)

Read-only Cost Management query of 2026-12-17 on v1's resource groups (`rg-ontaix-dev-frc`, its node group `MC_rg-ontaix-dev-frc_aks-ontaix-dev-frc_francecentral`, `rg-ontaix-tfstate-frc`), actual cost in USD, the billing currency:

| Month | Environment group | Node group | State group | Total (USD) | Total (EUR, at 0.9115) |
|---|---|---|---|---|---|
| September 2026 (from creation) | 68.37 | 16.48 | 0.00 | 84.86 | 77.35 |
| October 2026 | 97.48 | 169.75 | 0.00 | 267.23 | 243.58 |
| November 2026 | 93.73 | 163.97 | 0.00 | 257.71 | 234.90 |
| December 2026 (1 to 17) | 50.40 | 89.40 | 0.00 | 139.80 | 127.43 |

This is v1's environment: one D4s_v5 node most of the time, the same PostgreSQL, registry, vault, speech and model resources as V2 dev. Ontaix V2 has spent nothing on Azure yet: its resource groups do not exist until the owner runs `infra/scripts/bootstrap-azure.sh`. v1's environment keeps costing about EUR 235 a month until the owner retires it; its group carries `expires=2026-12-31`.

## What Would Change These Estimates

- The node count of dev, once V2's worker, data plane, Trino and engine run on it: the largest line, measured in the first weekly report.
- The size of the evaluation runs, once the gold sets exist.
- The decision of trial T-006: a different model for client content changes the price per token of most model lines.
- A reservation or savings plan for the production nodes, which the owner decides with the production spend (W7).
