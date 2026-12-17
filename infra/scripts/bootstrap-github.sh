#!/usr/bin/env bash
# GitHub half of the bootstrap. Run from the repository root with a signed-in GitHub CLI, after
# bootstrap-azure.sh wrote infra/scripts/ontaix-ci.env:
#   bash infra/scripts/bootstrap-github.sh
# Sets, on the repository named in ontaix-ci.env (slimfarhanigithub/ontaix-v2 by default):
#   - secrets AZURE_CLIENT_ID, AZURE_TENANT_ID, AZURE_SUBSCRIPTION_ID (identifiers, kept as
#     secrets so they stay out of logs);
#   - variables TF_STATE_RESOURCE_GROUP, TF_STATE_STORAGE_ACCOUNT, TF_STATE_CONTAINER and
#     AZURE_CI_PRINCIPAL_ID;
#   - the azure-dev environment, created only when it does not exist.
# Once the three secrets exist, infra.yml and deploy.yml stop skipping and sign in to Azure.
set -euo pipefail
ENV_FILE="$(cd "$(dirname "$0")" && pwd)/ontaix-ci.env"
[ -f "$ENV_FILE" ] || { echo "BLOCKED: $ENV_FILE missing; run bootstrap-azure.sh first." >&2; exit 1; }
gh auth status >/dev/null 2>&1 || { echo "BLOCKED: no signed-in GitHub CLI session (gh auth login)." >&2; exit 1; }
set -a; . "$ENV_FILE"; set +a
REPO="${GITHUB_REPO:?ontaix-ci.env names no GITHUB_REPO; run bootstrap-azure.sh again}"

for s in AZURE_CLIENT_ID AZURE_TENANT_ID AZURE_SUBSCRIPTION_ID; do
  [ -n "${!s:-}" ] || { echo "BLOCKED: $s is empty in $ENV_FILE." >&2; exit 1; }
  gh secret set "$s" --repo "$REPO" --body "${!s}"
done
for v in TF_STATE_RESOURCE_GROUP TF_STATE_STORAGE_ACCOUNT TF_STATE_CONTAINER AZURE_CI_PRINCIPAL_ID; do
  [ -n "${!v:-}" ] || { echo "BLOCKED: $v is empty in $ENV_FILE." >&2; exit 1; }
  gh variable set "$v" --repo "$REPO" --body "${!v}"
done
if gh api "repos/$REPO/environments/azure-dev" >/dev/null 2>&1; then
  echo "Environment azure-dev exists; left as it is."
else
  gh api --method PUT -H "Accept: application/vnd.github+json" "repos/$REPO/environments/azure-dev" >/dev/null
  echo "Created environment azure-dev."
fi
echo "Configured $REPO: three Azure secrets, four variables, environment azure-dev."
