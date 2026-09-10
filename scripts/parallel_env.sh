#!/usr/bin/env bash
# Sourced again inside tmux, whose server may predate these settings.
source "$(dirname -- "${BASH_SOURCE[0]}")/robust_proxy_env.sh" || return 1
export ALPHA_LOCAL_CONTEXT=1 ALPHA_EXECUTOR_WORKERS="${ALPHA_EXECUTOR_WORKERS:-35}" ALPHA_DRAFT_ONLY=0

export ALPHA_LLM_MODEL="${ALPHA_LLM_MODEL:-google/gemini-3-flash-preview}"
export ALPHA_FACTOR_TIMEOUT_SECONDS="${ALPHA_FACTOR_TIMEOUT_SECONDS:-240}" ALPHA_FACTOR_MEMORY_MB="${ALPHA_FACTOR_MEMORY_MB:-8192}"
