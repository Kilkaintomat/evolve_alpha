#!/bin/bash
# ts_alpha: последовательный запуск стадий отдельными процессами.
# Отдельные процессы нужны, чтобы fork воркеров каждой стадии происходил до
# инициализации OpenMP/LightGBM в родителе (fork-after-omp может виснуть).
# Использование: bash scripts/run_ts_alpha_stages.sh <out_dir> <procs> [stocks_csv]
set -u
cd "$(dirname "$0")/.."
export ALPHA_PARTITION=test
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export PYTHONPATH=src

OUT=${1:?out dir}
PROCS=${2:?procs}
STOCKS=${3:-}
EXTRA=""
[ -n "$STOCKS" ] && EXTRA="--stocks $STOCKS"

for st in features rank tune walkforward backtest portfolio report; do
  echo "=== stage $st ==="
  .venv/bin/python scripts/run_ts_alpha.py "$st" --procs "$PROCS" $EXTRA --out "$OUT" \
    || { echo "STAGE_FAILED $st"; exit 1; }
done
echo RUN_FINISHED
