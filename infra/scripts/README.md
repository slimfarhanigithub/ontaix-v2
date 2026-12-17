# Azure and GitHub Bootstrap of Ontaix V2

Two scripts give the repository `slimfarhanigithub/ontaix-v2` its own Azure foundation and its own CI identity. The owner runs them once, on his computer, because only his account can create role assignments in this tenant. CI never runs them.

Until they have run, the workflows `infra.yml` and `deploy.yml` skip their Azure jobs and say so in the run's summary; nothing fails and nothing is applied.

## What the Owner Runs

Run from the repository root in Git Bash, signed in to Azure (`az login`) as the owner and to GitHub (`gh auth login`) as `slimfarhanigithub`.

```bash
# 1. Azure: groups, state storage, CI identity and its trusts, role assignments (about 5 minutes).
SUBSCRIPTION="Microsoft Azure Sponsorship" bash infra/scripts/bootstrap-azure.sh

# 2. GitHub: three secrets, four variables, the azure-dev environment.
bash infra/scripts/bootstrap-github.sh
```

Both scripts are idempotent: run again, they change nothing that is already right. Step 1 writes `infra/scripts/ontaix-ci.env` (identifiers only, ignored by git), which step 2 reads.

```bash
# 3. First Terraform apply of the V2 dev environment, by the owner. CI cannot create role
#    assignments in this tenant, and the environment declares several; CI applies later changes.
#    This starts the monthly cost of the dev environment (estimate in docs/trials/T-005-cost.md).
set -a; . infra/scripts/ontaix-ci.env; set +a
export ARM_SUBSCRIPTION_ID="$AZURE_SUBSCRIPTION_ID" TF_VAR_subscription_id="$AZURE_SUBSCRIPTION_ID" \
       TF_VAR_ci_principal_id="$AZURE_CI_PRINCIPAL_ID"
cd infra/terraform/azure
terraform init -input=false \
  -backend-config="resource_group_name=$TF_STATE_RESOURCE_GROUP" \
  -backend-config="storage_account_name=$TF_STATE_STORAGE_ACCOUNT" \
  -backend-config="container_name=$TF_STATE_CONTAINER" \
  -backend-config="key=azure-dev.tfstate"
terraform plan -input=false -var-file=env/dev.tfvars -out=tfplan
# One write at a time: the Claude account refuses concurrent deployment writes.
terraform apply -input=false -parallelism=1 tfplan
cd ../../..
```

```bash
# 4. Check: a manual run of infra.yml plans with no change; then deploy.yml deploys.
gh workflow run infra.yml --repo slimfarhanigithub/ontaix-v2 --ref main
gh workflow run deploy.yml --repo slimfarhanigithub/ontaix-v2 --ref main -f certificate_issuer=letsencrypt-staging
```

Step 3 can wait until Ontaix V2 needs a deployed dev environment; steps 1 and 2 cost nothing measurable (a storage account holding a few kilobytes of state, and an identity).

## What Gets Created

```mermaid
flowchart LR
  subgraph GH["GitHub: slimfarhanigithub/ontaix-v2 (owner id 104561749, repository id 1500800423)"]
    PR["pull_request"]
    MAIN["refs/heads/main"]
    ENV["environment azure-dev"]
  end
  subgraph STATE["rg-ontaix-v2-tfstate-frc"]
    ID["id-ontaix-v2-cicd-frc"]
    ST["stontaixv2tfst&lt;hash&gt; / tfstate"]
  end
  subgraph DEV["rg-ontaix-v2-dev-frc"]
    TF["Terraform: AKS, PostgreSQL, registry, Key Vault, Foundry, Speech, monitoring"]
  end
  PR -- "ontaix-v2-github-pull-request" --> ID
  MAIN -- "ontaix-v2-github-main" --> ID
  ENV -- "ontaix-v2-github-azure-dev" --> ID
  ID -- "Storage Blob Data Contributor" --> ST
  ID -- "Contributor" --> DEV
```

| Name | Kind | Tags |
|---|---|---|
| `rg-ontaix-v2-tfstate-frc` | Resource group | project `ontaix-v2`, environment `shared`, owner, purpose `terraform-state-and-ci`, expires |
| `rg-ontaix-v2-dev-frc` | Resource group, adopted by Terraform | project `ontaix-v2`, environment `dev`, owner, purpose `development`, expires |
| `stontaixv2tfst<hash>` | Storage account, Entra only, versioned | project `ontaix-v2`, purpose `terraform-state` |
| `id-ontaix-v2-cicd-frc` | User-assigned managed identity, no secret | project `ontaix-v2`, purpose `cicd` |
| `ontaix-v2-github-azure-dev`, `ontaix-v2-github-main`, `ontaix-v2-github-pull-request` | Federated credentials on that identity | Subject `repo:slimfarhanigithub@104561749/ontaix-v2@1500800423:...` |

The CI identity holds Contributor on `rg-ontaix-v2-dev-frc` and Storage Blob Data Contributor on the state container, and nothing else. It cannot assign roles and has no right on any v1 group.

## What the Scripts Never Do

- Touch a v1 resource. Every name carries `-v2-`; the script stops if one does not. `rg-ontaix-dev-frc`, `rg-ontaix-tfstate-frc`, `id-ontaix-cicd-frc` and its credentials `github-azure-dev`, `github-main`, `github-pull-request` (trusting `slimfarhanigithub/ontaix`) are never read or written.
- Change a resource that exists without the tag `project=ontaix-v2`: the run stops with `BLOCKED` and the name.
- Update or delete a federated credential: one that exists with another subject stops the run.
- Trust a repository by name only: the owner id and repository id are read from GitHub, and the run stops if it cannot read them.
- Create, read or print a secret.

## Decision: Ontaix V2 Has Resource Groups of Its Own

**Context.** Assumption A-002 says the existing dev cluster is reused for dev. That cluster, `aks-ontaix-dev-frc`, lives in v1's group `rg-ontaix-dev-frc`, is managed by v1's Terraform state (`azure-dev.tfstate` in `stontaixtfstate738ee`) and runs v1's release `ontaix` in the namespace `ontaix`, deployed by v1's CI identity. The rule of this project is to create cloud resources only in this project's resource groups and never to delete one it did not create.

**Options.**

1. *Share v1's groups and state.* Two repositories would apply one Terraform state. The V2 configuration will diverge from v1's (worker, data plane, Trino, NAT gateway, a production environment), so each apply would undo the other's and could replace or destroy v1 resources. `deploy.yml` would also replace v1's running release. Rejected.
2. *Share v1's cluster, with V2 resources in a group of its own.* V2's CI identity would need a role on v1's cluster to deploy into it: a change to a resource V2 did not create, and a namespace beside v1's that a Contributor-level identity could still disrupt. V2's Terraform would have to read v1's cluster as data and could not manage its node pool, which V2's components size. Rejected.
3. *Groups of its own: `rg-ontaix-v2-tfstate-frc` and `rg-ontaix-v2-<env>-frc`.* The CI identity holds rights there only, so it cannot change v1 by construction. Chosen.

**Consequences.**

- V2 dev is a second environment beside v1's until the owner retires v1 (its group carries `expires=2026-12-31`). Its monthly cost is an estimate in `docs/trials/T-005-cost.md`; v1's measured cost stays v1's.
- A-002 holds for the subscription and the region, not for the cluster: the orchestrator logs the change of A-002.
- Names: the `<env>` part of `<type>-ontaix-<env>-<region>` starts with `v2-` (as `id-ontaix-speech-dev-frc` already qualifies a name), and the project tag is `ontaix-v2`, so the weekly cost report separates V2 from v1.
- The model quota is shared with v1: the V2 deployment of `gpt-6-sol` takes 300 of the 333 data-zone units v1 leaves free in France Central.
