#!/usr/bin/env bash
# Two isolated protocol variants, no mutation of earlier experiment processes.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
VARIANT="${1:?membership or signal}"; RUN_NAME="${2:?expN}"; MODE="${3:-launch}"
[[ "$VARIANT" == membership || "$VARIANT" == signal ]] || exit 2
[[ "$RUN_NAME" =~ ^exp[0-9]+$ ]] || exit 2
mkdir -p reports/value_evolution .runtime .tmp
if [[ "$MODE" == launch ]]; then
  [[ ! -e "experiments/exp_${RUN_NAME#exp}" ]] || { echo "Experiment exists"; exit 2; }
  TMUX_BIN="$(command -v tmux || true)"
  [[ -n "$TMUX_BIN" ]] || TMUX_BIN="$HOME/miniforge3/bin/tmux"
  # Use a private socket; pass protocol arguments, not secrets in tmux argv.
  printf -v INNER 'cd %q && bash scripts/run_value.sh %q %q inner > %q 2>&1' \
    "$ROOT" "$VARIANT" "$RUN_NAME" "$ROOT/reports/value_evolution/${RUN_NAME}_launch.log"
  "$TMUX_BIN" -S "$ROOT/.runtime/value_tmux.sock" new-session -d -s "value_$RUN_NAME" "$INNER"
  echo "Started value_$RUN_NAME; $ROOT/reports/value_evolution/${RUN_NAME}_launch.log"
  exit 0
fi
[[ "$MODE" == inner || "$MODE" == dry-run ]] || exit 2
export VALUE_VARIANT="$VARIANT"
[[ "$MODE" != dry-run ]] || export ALPHA_DRY_RUN=1
source scripts/value_env.sh
export ALPHA_LLM_COST_LEDGER="$PWD/reports/value_evolution/${RUN_NAME}_usage.jsonl"
export ALPHA_LLM_COST_SUMMARY="$PWD/reports/value_evolution/${RUN_NAME}_cost.json"
export ALPHA_MECHANISM_LEDGER="$PWD/reports/value_evolution/${RUN_NAME}_mechanisms.jsonl"
export GIGAEVO_PROMPT_LOG_DIR="$PWD/reports/value_evolution/${RUN_NAME}_prompts"
export ALPHA_RUN_IN_TMUX=1
ARGS=(--name "$RUN_NAME" --epochs 35 --candidates 40 --parallel 26 --dags 26
      --contour intraday_hour --fitness ic --fitness-book b2 --seeds alpha_448_hourly
      --model "$ALPHA_LLM_MODEL" --log-level INFO --metrics-interval 120)
if [[ "$MODE" == dry-run ]]; then
  exec bash scripts/run_alpha.sh "${ARGS[@]}" --dry-run
fi
.venv/bin/python scripts/robust_preflight.py
exec taskset -c "$ALPHA_CPU_LIST" bash scripts/run_alpha.sh "${ARGS[@]}"
