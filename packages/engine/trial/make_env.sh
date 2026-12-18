#!/usr/bin/env bash
# Writes .engine/engine.env, the environment of the engine for trial T-001, with fresh random
# passwords. Run from the repository root: bash packages/engine/trial/make_env.sh
# The file is git-ignored and is never printed.
set -euo pipefail
mkdir -p .engine/secrets .engine/logs
pw() { head -c 32 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 32; }
PG_PW="$(pw)"
PROXY=http://t001-model-proxy:8000
umask 077
cat > .engine/engine.env <<ENV
T001_ENGINE_PG_PASSWORD=${PG_PW}
POSTGRES_USER=postgres
POSTGRES_PASSWORD=${PG_PW}
POSTGRES_DATABASE=auto_ontology
REASONING_ENDPOINT=${PROXY}/reasoning/v1
REASONING_MODEL=azure/gpt-6-sol
REASONING_API_KEY=entra-id-added-by-the-proxy
NON_REASONING_ENDPOINT=${PROXY}/nonreasoning/v1
NON_REASONING_MODEL=azure/gpt-6-sol
NON_REASONING_API_KEY=entra-id-added-by-the-proxy
DEFAULT_MODELS_ENDPOINT=${PROXY}/reasoning/v1
DEFAULT_MODELS_MODEL=azure/gpt-6-sol
DEFAULT_MODELS_API_KEY=entra-id-added-by-the-proxy
EMBED_ENDPOINT=${PROXY}/embed/v1
EMBED_MODEL=BAAI/bge-base-en-v1.5
EMBED_API_KEY=local
EMBED_DIMENSIONS=768
RERANK_ENDPOINT=${PROXY}/rerank/rerank
RERANK_MODEL=BAAI/bge-reranker-base
RERANK_API_KEY=local
SEMANTIC_COMPILATION_ENABLED=true
SEMANTIC_LLM_MAX_INFLIGHT=4
LLM_MAX_INFLIGHT=4
AUTH_SECRET=$(pw)
APP_URL=http://localhost:3000
ENV
echo "wrote .engine/engine.env"
