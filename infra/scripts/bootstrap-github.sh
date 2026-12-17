#!/usr/bin/env bash
# GitHub half of the bootstrap. Run from the repository root with a signed-in GitHub CLI, twice:
#   bash infra/scripts/bootstrap-github.sh
# Every run, on slimfarhanigithub/ontaix-v2 (or GITHUB_REPO):
#   - sets the repository's OIDC subject template to repo, context and ref, so a job of the
#     azure-dev environment on main gets a subject ending :environment:azure-dev:ref:refs/heads/main.
#     The environment alone limits nothing on this plan (no protection rules on GitHub Free for a
#     private repository); with the ref in the subject, only main can obtain the Azure token;
#   - creates the azure-dev environment when it does not exist.
# Once bootstrap-azure.sh has written infra/scripts/ontaix-ci.env (second run), also sets:
#   - secrets AZURE_CLIENT_ID, AZURE_TENANT_ID, AZURE_SUBSCRIPTION_ID (identifiers, kept as
#     secrets so they stay out of logs);
#   - variables TF_STATE_RESOURCE_GROUP, TF_STATE_STORAGE_ACCOUNT, TF_STATE_CONTAINER and
#     AZURE_CI_PRINCIPAL_ID.
# Once the three secrets exist, infra.yml and deploy.yml stop skipping and sign in to Azure.
set -euo pipefail
ENV_FILE="$(cd "$(dirname "$0")" && pwd)/ontaix-ci.env"
gh auth status >/dev/null 2>&1 || { echo "BLOCKED: no signed-in GitHub CLI session (gh auth login)." >&2; exit 1; }
if [ -f "$ENV_FILE" ]; then
  set -a; . "$ENV_FILE"; set +a
fi
REPO="${GITHUB_REPO:-slimfarhanigithub/ontaix-v2}"

echo "OIDC subject template of $REPO: repo, context, ref"
gh api --method PUT -H "Accept: application/vnd.github+json" "repos/$REPO/actions/oidc/customization/sub" \
  -F use_default=false -f 'include_claim_keys[]=repo' -f 'include_claim_keys[]=context' -f 'include_claim_keys[]=ref' >/dev/null
gh api "repos/$REPO/actions/oidc/customization/sub" --jq '"  use_default=\(.use_default) include_claim_keys=\(.include_claim_keys)"'

if gh api "repos/$REPO/environments/azure-dev" >/dev/null 2>&1; then
  echo "Environment azure-dev exists; left as it is."
else
  gh api --method PUT -H "Accept: application/vnd.github+json" "repos/$REPO/environments/azure-dev" >/dev/null
  echo "Created environment azure-dev."
fi

if [ ! -f "$ENV_FILE" ]; then
  echo "Next: run infra.yml on main (gh workflow run infra.yml --repo $REPO --ref main), read the subject its"
  echo "'oidc subject' job prints, run bootstrap-azure.sh with OIDC_SUBJECT set to it, then run this script again."
  exit 0
fi

for s in AZURE_CLIENT_ID AZURE_TENANT_ID AZURE_SUBSCRIPTION_ID; do
  [ -n "${!s:-}" ] || { echo "BLOCKED: $s is empty in $ENV_FILE." >&2; exit 1; }
  gh secret set "$s" --repo "$REPO" --body "${!s}"
done
for v in TF_STATE_RESOURCE_GROUP TF_STATE_STORAGE_ACCOUNT TF_STATE_CONTAINER AZURE_CI_PRINCIPAL_ID; do
  [ -n "${!v:-}" ] || { echo "BLOCKED: $v is empty in $ENV_FILE." >&2; exit 1; }
  gh variable set "$v" --repo "$REPO" --body "${!v}"
done
echo "Configured $REPO: OIDC subject template, environment azure-dev, three Azure secrets, four variables."
