#!/usr/bin/env bash
# Writes a fresh Entra ID token for Azure OpenAI to .engine/secrets/aoai_token, read by the model
# proxy of trial T-001 on every call. Uses the signed-in Azure CLI; the token is never printed.
# Run from the repository root before a run and again within the hour: bash packages/engine/trial/refresh_token.sh
set -euo pipefail
mkdir -p .engine/secrets
umask 077
az account get-access-token --resource https://cognitiveservices.azure.com --query accessToken -o tsv > .engine/secrets/aoai_token.new
mv .engine/secrets/aoai_token.new .engine/secrets/aoai_token
az account get-access-token --resource https://cognitiveservices.azure.com --query expiresOn -o tsv | sed 's/^/token expires on /'
