#!/usr/bin/env bash
# Флип-прогоны ts-альфы: знак сигнала перевёрнут (run_ts_alpha.py --flip).
#
# Для каждого прогона создаётся каталог experiments/<run>_flip с симлинками на
# features/ranking/tuning/walkforward оригинала (переобучения нет, сигналы те же),
# затем гоняются стадии backtest -> portfolio -> report с --flip. Каждая стадия
# отдельным процессом (как в run_ts_alpha_stages.sh): форк после OpenMP зависает.
#
#   bash scripts/run_ts_flip.sh [procs]
set -u
cd "$(dirname "$0")/.."
PROCS="${1:-12}"
export ALPHA_PARTITION=test PYTHONPATH=src
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1

RUNS="ts_alpha_v1 ts_alpha_v2_all448 ts_alpha_v3_tsic ts_alpha_exp21 ts_alpha_exp22 \
ts_alpha_exp23 ts_alpha_exp24 ts_alpha_exp25 ts_alpha_exp26 ts_alpha_exp27"

for run in $RUNS; do
    src="experiments/$run"
    dst="experiments/${run}_flip"
    if [ ! -d "$src/walkforward" ]; then
        echo "SKIP $run: нет walkforward/"
        continue
    fi
    mkdir -p "$dst"
    for sub in features ranking tuning walkforward; do
        [ -e "$src/$sub" ] && ln -sfn "../$run/$sub" "$dst/$sub"
    done
    [ -f "$src/exp_features_meta.json" ] && \
        ln -sf "../$run/exp_features_meta.json" "$dst/exp_features_meta.json"
    echo "=== $run -> ${run}_flip ==="
    for stage in backtest portfolio report; do
        .venv/bin/python scripts/run_ts_alpha.py "$stage" --out "$dst" \
            --procs "$PROCS" --flip \
            --label "flip of $run (sign inverted at backtest read)"
        rc=$?
        echo "--- $run $stage exit=$rc ---"
        [ $rc -ne 0 ] && break
    done
done
echo DONE_FLIP_ALL
