#!/usr/bin/env bash
# One-time Azure foundation for Ontaix V2 (repository slimfarhanigithub/ontaix-v2). Run by the
# owner with a signed-in Azure CLI, from the repository root, after bootstrap-github.sh has set
# the repository's OIDC subject and one run of infra.yml has printed it:
#   SUBSCRIPTION="<name or id>" OIDC_SUBJECT="<subject printed by the run>" \
#     bash infra/scripts/bootstrap-azure.sh
# Idempotent: re-running converges to the same state. Never creates, reads or prints a secret.
#
# Ontaix V2 owns every resource this script touches. All of them carry "-v2-" in their name and
# the tag project=ontaix-v2, and the script refuses to change a resource that exists without that
# tag. It never updates or deletes a federated credential, an identity, a group or a storage
# account: what exists with the wrong content stops the run with BLOCKED and a reason. v1's
# resources (rg-ontaix-dev-frc, rg-ontaix-tfstate-frc, id-ontaix-cicd-frc and its three trusts)
# are never read or written.
#
# The CI identity is a write identity: Contributor on the environment group here, and through
# Terraform Key Vault Secrets Officer and Kubernetes cluster admin; the state it writes holds the
# database passwords. It is trusted for one subject only: a job of the azure-dev environment
# running on refs/heads/main. No pull request and no other branch can obtain a token for it.
#
# Creates when missing:
#   - the resource providers used by infra/terraform/azure (registration is subscription-wide and
#     only ever adds a provider);
#   - rg-ontaix-v2-tfstate-frc: the Terraform state storage account (Entra-only access, TLS 1.2,
#     versioning, soft delete) and the CI identity;
#   - rg-ontaix-v2-<environment>-frc: the environment group, which Terraform then adopts;
#   - the CI identity id-ontaix-v2-cicd-frc, a user-assigned managed identity (no secret or
#     certificate by construction), with one federated credential: OIDC_SUBJECT, which must be
#     the azure-dev environment of ontaix-v2 on refs/heads/main;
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
OIDC_SUBJECT="${OIDC_SUBJECT:?Set OIDC_SUBJECT to the subject printed by the oidc-subject job of infra.yml run on main}"

ENV_RG="rg-${PROJECT}-${GENERATION}-${ENVIRONMENT}-${LOCATION_SHORT}"
STATE_RG="rg-${PROJECT}-${GENERATION}-tfstate-${LOCATION_SHORT}"
STATE_CONTAINER="tfstate"
CI_IDENTITY="id-${PROJECT}-${GENERATION}-cicd-${LOCATION_SHORT}"
# Prefixed so that it cannot be mistaken for one of v1's credentials (github-azure-dev,
# github-main, github-pull-request on id-ontaix-cicd-frc), though those live on another identity.
TRUST_NAME="${PROJECT}-${GENERATION}-github-azure-dev-main"
OIDC_ISSUER="https://token.actions.githubusercontent.com"
OIDC_AUDIENCE="api://AzureADTokenExchange"
OUT_FILE="$(cd "$(dirname "$0")" && pwd)/ontaix-ci.env"

blocked() { echo "BLOCKED: $*" >&2; exit 1; }
GUID_RE='^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$'

for name in "$ENV_RG" "$STATE_RG" "$CI_IDENTITY"; do
  [[ "$name" == *"-${GENERATION}-"* ]] || blocked "$name does not carry -${GENERATION}-; refusing to touch a name v1 may own."
done

az account show --output none 2>/dev/null || blocked "no signed-in Azure CLI session (az login)."
az account set --subscription "$SUBSCRIPTION"
SUBSCRIPTION_ID="$(az account show --query id -o tsv)"
TENANT_ID="$(az account show --query tenantId -o tsv)"
OWNER_OBJECT_ID="$(az ad signed-in-user show --query id -o tsv)"
echo "Subscription $SUBSCRIPTION_ID, tenant $TENANT_ID"

# bootstrap-github.sh sets the repository's subject template to repo, context and ref, so the
# subject of a job in the azure-dev environment on main ends with
# :environment:azure-dev:ref:refs/heads/main. The repository part is ontaix-v2, written with or
# without its owner id and repository id. Any other subject stops the run.
REPO_OWNER="${GITHUB_REPO%%/*}"; REPO_NAME="${GITHUB_REPO#*/}"
SUBJECT_RE="^repo:${REPO_OWNER}(@[0-9]+)?/${REPO_NAME}(@[0-9]+)?:environment:azure-dev:ref:refs/heads/main$"
[[ "$OIDC_SUBJECT" =~ $SUBJECT_RE ]] \
  || blocked "OIDC_SUBJECT '$OIDC_SUBJECT' is not the azure-dev environment of $GITHUB_REPO on refs/heads/main."
echo "Trusting $OIDC_SUBJECT"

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
# Previous versions of the state hold replaced secrets and personal values (the owner's email):
# they are deleted once 30 days have passed since they were written (L-091). Azure measures a
# previous version from the time it was written, not from the time it was replaced, and a deleted
# version stays soft-deleted for the 30 days of delete retention above. The account is ours (its
# tag was checked), this is its only policy, and Azure writes a policy whole, so it is set on
# every run; a change takes effect within 24 hours.
STATE_POLICY='{"rules":[{"name":"delete-previous-state-versions","enabled":true,"type":"Lifecycle","definition":{"filters":{"blobTypes":["blockBlob"],"prefixMatch":["tfstate/"]},"actions":{"version":{"delete":{"daysAfterCreationGreaterThan":30}}}}}]}'
az storage account management-policy create --account-name "$STATE_ACCOUNT" --resource-group "$STATE_RG" \
  --policy "$STATE_POLICY" --output none
echo "  lifecycle: previous versions of the state deleted 30 days after they were written"
STATE_ACCOUNT_ID="$(az storage account show --name "$STATE_ACCOUNT" --resource-group "$STATE_RG" --query id -o tsv)"
# The owner needs data-plane access to create the container and to run Terraform locally.
NOT_GRANTED=()
grant() {
  local what="$1"; shift
  if ! az role assignment create "$@" --output none; then
    echo "WARNING: could not grant $what." >&2
    NOT_GRANTED+=("$what")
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

# Create-only, and one credential only. A credential with another name, subject, issuer or
# audience on this identity stops the run: it is never updated or deleted here.
# Managed identities reject concurrent federated-credential writes; this runs one at a time.
echo "Ensuring the federated credential $TRUST_NAME"
credentials="$(az identity federated-credential list --identity-name "$CI_IDENTITY" --resource-group "$STATE_RG" \
  --query "[].[name, subject, issuer, join(',', audiences)]" -o tsv)"
found=""
while IFS=$'\t' read -r name subject issuer audiences; do
  [ -n "$name" ] || continue
  [ "$name" = "$TRUST_NAME" ] \
    || blocked "unexpected federated credential '$name' ($subject) on $CI_IDENTITY. Only $TRUST_NAME may exist; remove it in the portal after review, then run again."
  [ "$subject" = "$OIDC_SUBJECT" ] && [ "$issuer" = "$OIDC_ISSUER" ] && [ "$audiences" = "$OIDC_AUDIENCE" ] \
    || blocked "federated credential $TRUST_NAME trusts subject '$subject', issuer '$issuer', audiences '$audiences'; expected '$OIDC_SUBJECT', '$OIDC_ISSUER', '$OIDC_AUDIENCE'. This script never updates a credential."
  found="yes"
done <<<"$credentials"
if [ -n "$found" ]; then
  echo "  $TRUST_NAME already trusts $OIDC_SUBJECT"
else
  az identity federated-credential create --name "$TRUST_NAME" --identity-name "$CI_IDENTITY" \
    --resource-group "$STATE_RG" --issuer "$OIDC_ISSUER" --subject "$OIDC_SUBJECT" \
    --audiences "$OIDC_AUDIENCE" --output none
  echo "  created $TRUST_NAME for $OIDC_SUBJECT"
fi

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
echo "Wrote $OUT_FILE (identifiers only)."
if [ "${#NOT_GRANTED[@]}" -gt 0 ]; then
  echo "NOT GRANTED (grant each in the portal, or ask the tenant's administrator, then run again):" >&2
  printf '  - %s\n' "${NOT_GRANTED[@]}" >&2
  exit 2
fi
echo "Done: every role granted."
