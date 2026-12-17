# Azure and GitHub Bootstrap of Ontaix V2

Two scripts give the repository `slimfarhanigithub/ontaix-v2` its own Azure foundation and its own CI identity. The owner runs them, on his computer, because only his account can create role assignments in this tenant. CI never runs them.

Until they have run, the workflows `infra.yml` and `deploy.yml` skip their Azure jobs and say so in the run's summary; nothing fails and nothing is applied.

## What the Owner Runs

Run from the repository root in Git Bash, signed in to Azure (`az login`) as the owner and to GitHub (`gh auth login`) as `slimfarhanigithub`. Both scripts are idempotent: run again, they change nothing that is already right.

```bash
# 1. GitHub, first run: the repository's OIDC subject template (repo, context, ref) and the
#    azure-dev environment. It stops after this and says what comes next.
bash infra/scripts/bootstrap-github.sh

# 2. Read the exact subject before trusting it: one manual run of infra.yml on main. Its job
#    "oidc subject" prints the subject of a job of the azure-dev environment (never the token).
gh workflow run infra.yml --repo slimfarhanigithub/ontaix-v2 --ref main
sleep 10   # let the run register before it is looked up
gh run watch --repo slimfarhanigithub/ontaix-v2 "$(gh run list --repo slimfarhanigithub/ontaix-v2 --workflow infra.yml --limit 1 --json databaseId --jq '.[0].databaseId')"
gh run view --repo slimfarhanigithub/ontaix-v2 --log "$(gh run list --repo slimfarhanigithub/ontaix-v2 --workflow infra.yml --limit 1 --json databaseId --jq '.[0].databaseId')" | grep 'sub: '
#    Expected: repo:slimfarhanigithub/ontaix-v2:environment:azure-dev:ref:refs/heads/main
#    (the repository may also be written with its ids). The script refuses any other shape.

# 3. Azure: groups, state storage, the CI identity and its one credential, role assignments
#    (about 5 minutes). Paste the subject read in step 2.
SUBSCRIPTION="Microsoft Azure Sponsorship" \
OIDC_SUBJECT="repo:slimfarhanigithub/ontaix-v2:environment:azure-dev:ref:refs/heads/main" \
  bash infra/scripts/bootstrap-azure.sh

# 4. GitHub, second run: three secrets and four variables from infra/scripts/ontaix-ci.env.
bash infra/scripts/bootstrap-github.sh
```

Step 3 writes `infra/scripts/ontaix-ci.env` (identifiers only, ignored by git), which step 4 reads. If a role cannot be granted, step 3 ends with the list of roles not granted and exit code 2.

```bash
# 5. First Terraform apply of the V2 dev environment, by the owner. CI cannot create role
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
# One write at a time: the Foundry resource of the teach extraction models refuses concurrent
# deployment writes.
terraform apply -input=false -parallelism=1 tfplan
cd ../../..
```

```bash
# 6. Check: a manual run of infra.yml plans with no change; then deploy.yml deploys.
gh workflow run infra.yml --repo slimfarhanigithub/ontaix-v2 --ref main
gh workflow run deploy.yml --repo slimfarhanigithub/ontaix-v2 --ref main -f certificate_issuer=letsencrypt-staging
```

Step 5 can wait until Ontaix V2 needs a deployed dev environment; steps 1 to 4 cost nothing measurable (a storage account holding a few kilobytes of state, and an identity).

## What Gets Created

```mermaid
flowchart LR
  subgraph GH["GitHub: slimfarhanigithub/ontaix-v2"]
    MAINENV["job of environment azure-dev on refs/heads/main"]
    PR["pull request or other branch"]
  end
  subgraph STATE["rg-ontaix-v2-tfstate-frc"]
    ID["id-ontaix-v2-cicd-frc"]
    ST["stontaixv2tfst&lt;hash&gt; / tfstate"]
  end
  subgraph DEV["rg-ontaix-v2-dev-frc"]
    KV["Key Vault"]
    AKS["AKS cluster"]
    OTHER["PostgreSQL, registry, Foundry, Speech, monitoring"]
  end
  MAINENV -- "ontaix-v2-github-azure-dev-main" --> ID
  PR -. "no credential: no token" .-> ID
  ID -- "Storage Blob Data Contributor" --> ST
  ID -- "Contributor" --> DEV
  ID -- "Key Vault Secrets Officer (Terraform)" --> KV
  ID -- "AKS RBAC Cluster Admin (Terraform)" --> AKS
```

| Name | Kind | Tags |
|---|---|---|
| `rg-ontaix-v2-tfstate-frc` | Resource group | project `ontaix-v2`, environment `shared`, owner, purpose `terraform-state-and-ci`, expires |
| `rg-ontaix-v2-dev-frc` | Resource group, adopted by Terraform | project `ontaix-v2`, environment `dev`, owner, purpose `development`, expires |
| `stontaixv2tfst<hash>` | Storage account, Entra only, versioned | project `ontaix-v2`, purpose `terraform-state` |
| `id-ontaix-v2-cicd-frc` | User-assigned managed identity, no secret | project `ontaix-v2`, purpose `cicd` |
| `ontaix-v2-github-azure-dev-main` | The one federated credential on that identity | Subject: the `OIDC_SUBJECT` of step 3, `...:environment:azure-dev:ref:refs/heads/main` |

## The Rights of the CI Identity

The CI identity is a write identity. It holds four rights, and no right on any v1 group:

| Right | Scope | Granted by | What it allows |
|---|---|---|---|
| Contributor | `rg-ontaix-v2-dev-frc` | `bootstrap-azure.sh` | Create, change and delete every resource of the dev environment; it cannot assign roles |
| Storage Blob Data Contributor | The `tfstate` container | `bootstrap-azure.sh` | Read and write the Terraform state, which holds the PostgreSQL administrator and API passwords in clear |
| Key Vault Secrets Officer | The dev Key Vault | Terraform (`keyvault.tf`), owner's apply | Read and write every secret of the vault, the database URLs among them |
| Azure Kubernetes Service RBAC Cluster Admin | The dev cluster | Terraform (`aks.tf`), owner's apply | Everything inside Kubernetes: the deploy workflow installs cluster-wide charts, which needs cluster-admin |

Residual risk, accepted for dev and recorded in `aks.tf`: Contributor on the group includes `managedClusters/write`, so this identity could turn the cluster's local accounts back on and fetch the static admin certificate. Both are audited control-plane writes. The rights shrink to Writer on three namespaces the day the owner installs the platform charts himself.

Because of these rights, only one subject receives a token: a job of the `azure-dev` environment running on `refs/heads/main`. The environment alone limits nothing on GitHub Free for a private repository (it has no protection rules), so the subject template puts the ref in the subject. Pull requests and other branches get no token: `infra.yml` checks pull requests with `terraform fmt` and `validate` only. A plan on pull requests would need a separate identity with Reader rights only, added after its own review.

## What the Scripts Never Do

- Touch a v1 resource. Every name carries `-v2-`; the script stops if one does not. `rg-ontaix-dev-frc`, `rg-ontaix-tfstate-frc`, `id-ontaix-cicd-frc` and its credentials `github-azure-dev`, `github-main`, `github-pull-request` (trusting `slimfarhanigithub/ontaix`) are never read or written.
- Change a resource that exists without the tag `project=ontaix-v2`: the run stops with `BLOCKED` and the name.
- Update or delete a federated credential. Any credential on the identity other than `ontaix-v2-github-azure-dev-main`, or that one with another subject, issuer or audience, stops the run.
- Trust a subject that is not the `azure-dev` environment of `ontaix-v2` on `refs/heads/main`.
- Create, read or print a secret. The job "oidc subject" prints the claims of its token, never the token.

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
