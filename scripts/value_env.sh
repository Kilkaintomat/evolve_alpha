#!/usr/bin/env bash
# Source with VALUE_VARIANT set. Credentials remain in ignored server files.
source "$(dirname -- "${BASH_SOURCE[0]}")/parallel_env.sh" || return 1
case "${VALUE_VARIANT:?Set membership or signal}" in membership|signal) ;; *) return 2 ;; esac
export ALPHA_INTRADAY_STUDY=1 ALPHA_FITNESS_BOOK=b2
export ALPHA_ROBUST_MANIFEST="$PWD/configs/value_${VALUE_VARIANT}.json"
export ALPHA_EVAL_HORIZON_BARS=2 ALPHA_TK_REBALANCE=2 ALPHA_B2_TOPK=3 ALPHA_B2_NDROP=1
export ALPHA_EVOLUTION_ALGORITHM=factor_3d_mechanisms
export ALPHA_FACTOR_TIMEOUT_SECONDS=600 ALPHA_FACTOR_MEMORY_MB=8192
export ALPHA_EXECUTOR_WORKERS=26 ALPHA_LLM_MODEL=google/gemini-3-flash-preview
export ALPHA_BEHAVIOR_KNOTS="$PWD/configs/robust_axes.json"
export ALPHA_B2_CAP=0.20
export ALPHA_CPU_LIST="$([ "$VALUE_VARIANT" = membership ] && echo 0-25 || echo 26-51)"
export ALPHA_EXPERIMENT_RANDOM_SEED=20260916
