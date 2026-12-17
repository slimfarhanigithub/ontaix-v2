#!/usr/bin/env bash
# Static checks of the Helm charts of infra/helm, run by ci.yml when a chart changes and runnable
# locally from the repository root:
#   bash infra/scripts/helm-check.sh            # uses `helm` from PATH
#   HELM=/path/to/helm bash infra/scripts/helm-check.sh
# 1. helm lint of each chart with its own defaults, as anyone installing it would start;
# 2. helm lint and helm template of the Ontaix chart with values-azure-dev.yaml and every value the
#    deploy workflow passes at install time (placeholders of the right shape: the checks read no
#    Azure resource), so the release that deploy.yml installs renders.
# Writes the rendered manifests to $OUT (default: a temporary folder) for inspection.
set -euo pipefail
HELM="${HELM:-helm}"
CHART=infra/helm/ontaix
OUT="${OUT:-$(mktemp -d)}"

DIGEST="sha256:$(printf '0%.0s' $(seq 1 64))"
DEPLOY_VALUES=(
  --values "$CHART/values-azure-dev.yaml"
  --set-string image.registry=crontaixv2devfrc00000.azurecr.io
  --set-string image.tag=0000000000000000000000000000000000000000
  --set-string "api.image.digest=$DIGEST"
  --set-string "gateway.image.digest=$DIGEST"
  --set-string "studio.image.digest=$DIGEST"
  --set-string workloadIdentity.clientId=00000000-0000-0000-0000-000000000000
  --set-string secrets.keyVault.name=kv-ontaixv2devfrc-00000
  --set-string api.env.ONTAIX_FOUNDRY_ENDPOINT=https://ais-ontaix-v2-dev-frc-00000.cognitiveservices.azure.com/
  --set-string api.env.ONTAIX_SPEECH_RESOURCE_ID=/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-ontaix-v2-dev-frc/providers/Microsoft.CognitiveServices/accounts/spch-ontaix-v2-dev-frc
  --set-string api.env.ONTAIX_SPEECH_ENDPOINT=https://spch-ontaix-v2-dev-frc-00000.cognitiveservices.azure.com/
  --set-string api.env.ONTAIX_SPEECH_CLIENT_ID=00000000-0000-0000-0000-000000000000
  --set-string ingress.host=ontaix-v2-dev.francecentral.cloudapp.azure.com
  --set-string ingress.clusterIssuer=letsencrypt-staging
)

failed=0
run() {
  echo "== $*"
  if ! "$@"; then failed=1; echo "FAILED: $*" >&2; fi
}
"$HELM" version --short
for chart in infra/helm/*/; do
  [ -f "$chart/Chart.yaml" ] && run "$HELM" lint "$chart"
done
run "$HELM" lint "$CHART" "${DEPLOY_VALUES[@]}"
echo "== $HELM template ontaix $CHART (dev values) > $OUT/ontaix-azure-dev.yaml"
if "$HELM" template ontaix "$CHART" --namespace ontaix "${DEPLOY_VALUES[@]}" > "$OUT/ontaix-azure-dev.yaml"; then
  echo "rendered $(grep -c '^kind:' "$OUT/ontaix-azure-dev.yaml") objects"
else
  failed=1; echo "FAILED: helm template with the dev values" >&2
fi
exit "$failed"
