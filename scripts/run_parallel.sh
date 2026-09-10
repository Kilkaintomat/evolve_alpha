#!/usr/bin/env bash
# Portable entry point for a new 30-epoch hourly run with the primary proxy.
set -euo pipefail
REPO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"
RUN_NAME=""; DRY_RUN=0
ARGS=("$@")
while (($#)); do
  case "$1" in
    --name) RUN_NAME="${2:?--name requires expN}"; shift 2 ;;
    --model) export ALPHA_LLM_MODEL="${2:?--model requires a model ID}"; shift 2 ;;
    --epochs) [[ "${2:-}" == 30 ]] || { echo 'This registered protocol requires 30 epochs' >&2; exit 2; }; shift 2 ;;
    --resume) echo 'This entry point starts a new experiment; resuming a frozen robust run is not supported' >&2; exit 2 ;;
    --dry-run) DRY_RUN=1; shift ;;
    *) shift ;;
  esac
done
[[ "$RUN_NAME" =~ ^exp[0-9]+$ ]] || { echo 'Usage: scripts/run_parallel.sh --name expN [--dry-run]' >&2; exit 2; }
export ALPHA_DRY_RUN="$DRY_RUN"
source scripts/parallel_env.sh
mkdir -p reports/parallel
export ALPHA_LLM_COST_LEDGER="$PWD/reports/parallel/${RUN_NAME}_llm_usage.jsonl"
export ALPHA_LLM_COST_SUMMARY="$PWD/reports/parallel/${RUN_NAME}_cost.json"
export ALPHA_CPU_LIST="${ALPHA_CPU_LIST:-$(.venv/bin/python - <<'PY'
import os
cpus=sorted(os.sched_getaffinity(0))
n=int(os.environ['ALPHA_EXECUTOR_WORKERS'])
if len(cpus)<n: raise SystemExit(f'Requested {n} workers, only {len(cpus)} CPUs are available')
print(','.join(map(str,cpus[:n])))
PY
)}"
if [[ "$DRY_RUN" == 0 && "${ALPHA_PARALLEL_LAUNCH_IN_TMUX:-0}" != 1 ]]; then
  [[ ! -e "experiments/exp_$((10#${RUN_NAME#exp}))" ]] || { echo 'Experiment already exists' >&2; exit 2; }
  TMUX_BIN="$(command -v tmux || true)"
  [[ -n "$TMUX_BIN" ]] || TMUX_BIN="$HOME/miniforge3/bin/tmux"
  printf -v QUOTED_ARGS ' %q' "${ARGS[@]}"
  printf -v QUOTED_ROOT '%q' "$PWD"
  TMUX_ENV=()
  for key in ALPHA_EXECUTOR_WORKERS ALPHA_CPU_LIST ALPHA_LLM_MODEL \
             ALPHA_FACTOR_TIMEOUT_SECONDS ALPHA_FACTOR_MEMORY_MB ALPHA_PROXY_CONFIG; do
    if [[ -v "$key" ]]; then TMUX_ENV+=(-e "$key=${!key}"); fi
  done
  TMUX_ENV+=(-e "ALPHA_MUTATION_MAX_ATTEMPTS=${ALPHA_MUTATION_MAX_ATTEMPTS:-4}"
             -e "ALPHA_MUTATION_TIMEOUT_SECONDS=${ALPHA_MUTATION_TIMEOUT_SECONDS:-180}"
             -e "ALPHA_MUTATION_MAX_AGE_SECONDS=${ALPHA_MUTATION_MAX_AGE_SECONDS:-1800}")
  "$TMUX_BIN" new-session -d "${TMUX_ENV[@]}" -s "parallel_${RUN_NAME}_launch" \
    "cd $QUOTED_ROOT && ALPHA_PARALLEL_LAUNCH_IN_TMUX=1 bash scripts/run_parallel.sh$QUOTED_ARGS > reports/parallel/${RUN_NAME}_launch.log 2>&1"
  echo "Detached launch: parallel_${RUN_NAME}_launch"
  exit 0
fi
if [[ "$DRY_RUN" == 0 ]]; then
  .venv/bin/python scripts/robust_preflight.py
fi
# The outer session already detaches the entire launch. Avoid a second tmux
# boundary that could reintroduce its server's stale environment.
RUN_PREFIX=()
if [[ "$DRY_RUN" == 0 ]]; then
  RUN_PREFIX=(env ALPHA_RUN_IN_TMUX=1 taskset -c "$ALPHA_CPU_LIST")
fi
exec "${RUN_PREFIX[@]}" bash scripts/run_alpha.sh --epochs 30 --candidates 40 \
  --parallel "$ALPHA_EXECUTOR_WORKERS" --dags "$ALPHA_EXECUTOR_WORKERS" \
  --contour intraday_hour --fitness ic --fitness-book b1 --seeds alpha_448_hourly \
  --model "$ALPHA_LLM_MODEL" --log-level INFO --metrics-interval 120 "${ARGS[@]}"
