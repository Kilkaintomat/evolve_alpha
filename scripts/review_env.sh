#!/usr/bin/env bash
# Offline review jobs use the frozen hourly protocol without LLM credentials.
REVIEW_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REVIEW_ROOT" || return 1
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR="$PWD/.tmp" XDG_CACHE_HOME="$PWD/.cache" MPLCONFIGDIR="$PWD/.cache/matplotlib" TMUX_TMPDIR="$PWD/.runtime"
mkdir -p "$TMPDIR" "$MPLCONFIGDIR" "$TMUX_TMPDIR"
export ALPHA_ROBUST_PROTOCOL=1 ALPHA_ROBUST_PHASE=admission
export ALPHA_ROBUST_MANIFEST="$PWD/configs/robust_split.json"
export ALPHA_PANEL_DIR="$PWD/data/panel_hourly"
export ALPHA_FITNESS_PARTITION=train ALPHA_FITNESS_END=2021-12-31T23:59:59
export ALPHA_EVAL_RESAMPLE=1h ALPHA_EVAL_LAG=decide_t_trade_t1_open
export ALPHA_EVAL_HORIZON_BARS=10 ALPHA_TK_REBALANCE=10 ALPHA_ANNUAL_BARS=2458
export ALPHA_TARGET_MODE=market ALPHA_MARKET_PROVIDER=imoex ALPHA_FITNESS_BOOK=b1
# This variable is a directory path; only an empty string disables clone filtering.
export ALPHA_CLONE_CACHE=""
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export PYTHONPATH="$PWD/src:$PWD/src/gigaevo_core:$PWD/src/alpha_factors_run/exp35"
export HF_HOME="$PWD/.cache/huggingface" TORCH_HOME="$PWD/.cache/torch" NUMBA_CACHE_DIR="$PWD/.cache/numba"
