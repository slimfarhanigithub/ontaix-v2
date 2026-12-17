#!/usr/bin/env bash
# One-time Azure foundation for Ontaix V2 (repository slimfarhanigithub/ontaix-v2). Run by the
# owner with a signed-in Azure CLI and GitHub CLI, from the repository root:
#   SUBSCRIPTION="<name or id>" bash infra/scripts/bootstrap-azure.sh
# Idempotent: re-running converges to the same state. Never creates, reads or prints a secret.
#
# Ontaix V2 owns every resource this script touches. All of them carry "-v2-" in their name and
# the tag project=ontaix-v2, and the script refuses to change a resource that exists without that
# tag. It never updates or deletes a federated credential, an identity, a group or a storage
# account: what exists with the wrong content stops the run with BLOCKED and a reason. v1's
# resources (rg-ontaix-dev-frc, rg-ontaix-tfstate-frc, id-ontaix-cicd-frc and its three trusts)
# are never read or written.
#
# Creates when missing:
#   - the resource providers used by infra/terraform/azure (registration is subscription-wide and
#     only ever adds a provider);
#   - rg-ontaix-v2-tfstate-frc: the Terraform state storage account (Entra-only access, TLS 1.2,
#     versioning, soft delete) and the CI identity;
#   - rg-ontaix-v2-<environment>-frc: the environment group, which Terraform then adopts;
#   - the CI identity id-ontaix-v2-cicd-frc, a user-assigned managed identity (no secret or
#     certificate by construction), trusted by GitHub OIDC for ontaix-v2 only, by owner id and
#     repository id: the azure-dev environment, the main branch and pull requests;
#   - role assignments: the CI identity gets Contributor on the environment group and Storage
#     Blob Data Contributor on the state container; the owner gets Storage Blob Data Contributor
#     on the state account. The CI identity gets no right anywhere else;
#   - infra/scripts/ontaix-ci.env, identifiers only, for bootstrap-github.sh (ignored by git).
set -euo pipefail
export MSYS_NO_PATHCONV=1

PROJECT="ontaix"
GENERATION="v2"
TAG_PROJECT="${PROJECT}-${GENERATION}"
LOCATION="${LOCATION:-francecentral}"
LOCATION_SHORT="${LOCATION_SHORT:-frc}"
ENVIRONMENT="${ENVIRONMENT:-dev}"
OWNER_TAG="${OWNER_TAG:-slim.farhani}"
EXPIRES="${EXPIRES:-2027-08-31}"
GITHUB_REPO="${GITHUB_REPO:-slimfarhanigithub/ontaix-v2}"
SUBSCRIPTION="${SUBSCRIPTION:?Set SUBSCRIPTION to the subscription name or id}"

ENV_RG="rg-${PROJECT}-${GENERATION}-${ENVIRONMENT}-${LOCATION_SHORT}"
STATE_RG="rg-${PROJECT}-${GENERATION}-tfstate-${LOCATION_SHORT}"
STATE_CONTAINER="tfstate"
CI_IDENTITY="id-${PROJECT}-${GENERATION}-cicd-${LOCATION_SHORT}"
# Prefixed so that no name can be mistaken for one of v1's (github-azure-dev, github-main,
# github-pull-request on id-ontaix-cicd-frc), even though they live on another identity.
TRUST_PREFIX="${PROJECT}-${GENERATION}-github"
OIDC_ISSUER="https://token.actions.githubusercontent.com"
OIDC_AUDIENCE="api://AzureADTokenExchange"
OUT_FILE="$(cd "$(dirname "$0")" && pwd)/ontaix-ci.env"

blocked() { echo "BLOCKED: $*" >&2; exit 1; }
GUID_RE='^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$'

for name in "$ENV_RG" "$STATE_RG" "$CI_IDENTITY"; do
  [[ "$name" == *"-${GENERATION}-"* ]] || blocked "$name does not carry -${GENERATION}-; refusing to touch a name v1 may own."
done

az account show --output none 2>/dev/null || blocked "no signed-in Azure CLI session (az login)."
gh auth status >/dev/null 2>&1 || blocked "no signed-in GitHub CLI session (gh auth login)."
az account set --subscription "$SUBSCRIPTION"
SUBSCRIPTION_ID="$(az account show --query id -o tsv)"
TENANT_ID="$(az account show --query tenantId -o tsv)"
OWNER_OBJECT_ID="$(az ad signed-in-user show --query id -o tsv)"
echo "Subscription $SUBSCRIPTION_ID, tenant $TENANT_ID"

# GitHub's OIDC subject names the repository as <owner>@<owner id>/<name>@<repository id>, so a
# renamed, deleted or re-created repository with the same name is not trusted. The ids are
# required: without them the run stops instead of trusting a name.
REPO_IDS="$(gh api "repos/$GITHUB_REPO" --jq '"\(.owner.id) \(.id)"' 2>/dev/null)" \
  || blocked "cannot read $GITHUB_REPO with the GitHub CLI; its owner id and repository id are required."
read -r OWNER_ID REPO_ID <<<"$REPO_IDS"
[[ "$OWNER_ID" =~ ^[0-9]+$ && "$REPO_ID" =~ ^[0-9]+$ ]] || blocked "unparseable ids '$REPO_IDS' for $GITHUB_REPO."
SUBJECT_REPO="${GITHUB_REPO%%/*}@${OWNER_ID}/${GITHUB_REPO#*/}@${REPO_ID}"
echo "Trusting $SUBJECT_REPO"

# A resource this script may change carries project=ontaix-v2; anything else is not ours. The
# argument is the value of its project tag.
ours() { [ "$1" = "$TAG_PROJECT" ]; }

echo "Registering resource providers"
for ns in Microsoft.ContainerService Microsoft.ContainerRegistry Microsoft.DBforPostgreSQL \
          Microsoft.KeyVault Microsoft.OperationalInsights Microsoft.OperationsManagement \
          Microsoft.Insights Microsoft.Consumption Microsoft.Network Microsoft.ManagedIdentity \
          Microsoft.Compute Microsoft.Storage Microsoft.CognitiveServices; do
  if [ "$(az provider show --namespace "$ns" --query registrationState -o tsv)" != "Registered" ]; then
    az provider register --namespace "$ns" --output none
  fi
done

echo "Ensuring resource groups"
ensure_group() {
  local group="$1"; shift
  if [ "$(az group exists --name "$group")" = "true" ]; then
    ours "$(az group show --name "$group" --query tags.project -o tsv)" \
      || blocked "$group exists without the tag project=$TAG_PROJECT: it was not created by this project."
    echo "  $group exists (project=$TAG_PROJECT)"
  else
    az group create --name "$group" --location "$LOCATION" --tags "$@" --output none
    echo "  created $group"
  fi
}
ensure_group "$ENV_RG"   project=$TAG_PROJECT environment=$ENVIRONMENT owner=$OWNER_TAG purpose=development expires=$EXPIRES
ensure_group "$STATE_RG" project=$TAG_PROJECT environment=shared owner=$OWNER_TAG purpose=terraform-state-and-ci expires=$EXPIRES
ENV_RG_ID="$(az group show --name "$ENV_RG" --query id -o tsv)"

echo "Ensuring Terraform state storage"
UNIQUE="$(printf '%s' "${SUBSCRIPTION_ID}-${STATE_RG}" | sha1sum | cut -c1-5)"
STATE_ACCOUNT="st${PROJECT}${GENERATION}tfst${UNIQUE}"
if az storage account show --name "$STATE_ACCOUNT" --resource-group "$STATE_RG" --output none 2>/dev/null; then
  ours "$(az storage account show --name "$STATE_ACCOUNT" --resource-group "$STATE_RG" --query tags.project -o tsv)" \
    || blocked "$STATE_ACCOUNT exists without the tag project=$TAG_PROJECT."
  echo "  $STATE_ACCOUNT exists"
else
  az storage account create --name "$STATE_ACCOUNT" --resource-group "$STATE_RG" --location "$LOCATION" \
    --sku Standard_LRS --kind StorageV2 --min-tls-version TLS1_2 --https-only true \
    --allow-blob-public-access false --allow-shared-key-access false \
    --tags project=$TAG_PROJECT environment=shared owner=$OWNER_TAG purpose=terraform-state expires=$EXPIRES \
    --output none
  az storage account blob-service-properties update --account-name "$STATE_ACCOUNT" --resource-group "$STATE_RG" \
    --enable-versioning true --enable-delete-retention true --delete-retention-days 30 --output none
  echo "  created $STATE_ACCOUNT"
fi
STATE_ACCOUNT_ID="$(az storage account show --name "$STATE_ACCOUNT" --resource-group "$STATE_RG" --query id -o tsv)"
# The owner needs data-plane access to create the container and to run Terraform locally.
grant() {
  local what="$1"; shift
  if ! az role assignment create "$@" --output none; then
    echo "WARNING: could not grant $what; grant it in the portal or ask the tenant's administrator." >&2
  fi
}
grant "Storage Blob Data Contributor on $STATE_ACCOUNT to the owner" \
  --assignee-object-id "$OWNER_OBJECT_ID" --assignee-principal-type User \
  --role "Storage Blob Data Contributor" --scope "$STATE_ACCOUNT_ID"
# Data-plane role assignments take up to a few minutes to propagate; retry the container creation.
for attempt in $(seq 1 12); do
  if az storage container create --name "$STATE_CONTAINER" --account-name "$STATE_ACCOUNT" --auth-mode login --output none 2>/dev/null; then
    break
  fi
  [ "$attempt" -lt 12 ] || blocked "could not create the state container after waiting for role propagation."
  echo "  waiting for role propagation ($attempt/12)"; sleep 15
done

echo "Ensuring the CI identity $CI_IDENTITY (OIDC only)"
# It lives in the state group, so destroying the environment group never removes CI's ability to
# recreate it.
if az identity show --name "$CI_IDENTITY" --resource-group "$STATE_RG" --output none 2>/dev/null; then
  ours "$(az identity show --name "$CI_IDENTITY" --resource-group "$STATE_RG" --query tags.project -o tsv)" \
    || blocked "$CI_IDENTITY exists without the tag project=$TAG_PROJECT."
  echo "  $CI_IDENTITY exists"
else
  az identity create --name "$CI_IDENTITY" --resource-group "$STATE_RG" --location "$LOCATION" \
    --tags project=$TAG_PROJECT environment=shared owner=$OWNER_TAG purpose=cicd expires=$EXPIRES --output none
  echo "  created $CI_IDENTITY"
fi
APP_ID="$(az identity show --name "$CI_IDENTITY" --resource-group "$STATE_RG" --query clientId -o tsv)"
SP_OBJECT_ID="$(az identity show --name "$CI_IDENTITY" --resource-group "$STATE_RG" --query principalId -o tsv)"
[[ "$APP_ID" =~ $GUID_RE ]] || blocked "unparseable clientId '$APP_ID'."
[[ "$SP_OBJECT_ID" =~ $GUID_RE ]] || blocked "unparseable principalId '$SP_OBJECT_ID'."

# Create-only: a credential that exists with another subject stops the run, it is never updated.
# Managed identities reject concurrent federated-credential writes; these run one at a time.
ensure_trust() {
  local name="$1" subject="$2" current
  current="$(az identity federated-credential list --identity-name "$CI_IDENTITY" --resource-group "$STATE_RG" \
    --query "[?name=='$name'].subject | [0]" -o tsv)"
  if [ -z "$current" ]; then
    echo "  creating federated credential $name"
    az identity federated-credential create --name "$name" --identity-name "$CI_IDENTITY" \
      --resource-group "$STATE_RG" --issuer "$OIDC_ISSUER" --subject "$subject" \
      --audiences "$OIDC_AUDIENCE" --output none
  elif [ "$current" = "$subject" ]; then
    echo "  federated credential $name already trusts $subject"
  else
    blocked "federated credential $name on $CI_IDENTITY trusts '$current', not '$subject'. This script never updates a credential; delete it in the portal if it is wrong, then run again."
  fi
}
ensure_trust "${TRUST_PREFIX}-azure-dev"    "repo:${SUBJECT_REPO}:environment:azure-dev"
ensure_trust "${TRUST_PREFIX}-main"         "repo:${SUBJECT_REPO}:ref:refs/heads/main"
ensure_trust "${TRUST_PREFIX}-pull-request" "repo:${SUBJECT_REPO}:pull_request"

echo "Granting roles to the CI identity"
# Contributor on the V2 environment group only; it cannot assign roles. Every role assignment that
# Terraform declares is applied by the owner's local `terraform apply`.
grant "Contributor on $ENV_RG to $CI_IDENTITY" \
  --assignee-object-id "$SP_OBJECT_ID" --assignee-principal-type ServicePrincipal \
  --role Contributor --scope "$ENV_RG_ID"
grant "Storage Blob Data Contributor on the state container to $CI_IDENTITY" \
  --assignee-object-id "$SP_OBJECT_ID" --assignee-principal-type ServicePrincipal \
  --role "Storage Blob Data Contributor" --scope "$STATE_ACCOUNT_ID/blobServices/default/containers/$STATE_CONTAINER"

cat > "$OUT_FILE" <<ENV
# Identifiers only, no secret. Consumed by infra/scripts/bootstrap-github.sh. Ignored by git:
# GitHub stores the subscription id as a secret, so it is not committed either.
GITHUB_REPO=$GITHUB_REPO
AZURE_CLIENT_ID=$APP_ID
AZURE_TENANT_ID=$TENANT_ID
AZURE_SUBSCRIPTION_ID=$SUBSCRIPTION_ID
AZURE_CI_PRINCIPAL_ID=$SP_OBJECT_ID
TF_STATE_RESOURCE_GROUP=$STATE_RG
TF_STATE_STORAGE_ACCOUNT=$STATE_ACCOUNT
TF_STATE_CONTAINER=$STATE_CONTAINER
ENV
echo "Done. Wrote $OUT_FILE (identifiers only)."
