#!/usr/bin/env bash
# Фаза 4 серии Э-3: одноразовое вскрытие отложенной выборки 2025+ для exp_21..27.
#
# По каждому эксперименту повторяет вызов stage3 из postrun (та же обвязка окружения,
# см. experiments/logs/exp<N>_launch.log), но БЕЗ --skip-holdout: stage3 вскрывает
# выборку (маркер experiments/exp_<N>/test/UNLOCKED_ONCE.flag, второй раз не откроется)
# и пишет champion/test_metrics.json + daily_holdout*.csv.
#
# ЗАПУСКАТЬ ТОЛЬКО ПОСЛЕ experiments/comparison_e3/frozen_choices.json.
#
#   tmux new-session -d -s e3_open 'bash scripts/series_open_holdout.sh 2>&1 | tee experiments/logs/e3_open_holdout.log'
set -u
B="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"  # корень репо от самого скрипта, без привязки к машине
cd "$B"
PY=.venv/bin/python

if [ ! -f experiments/comparison_e3/frozen_choices.json ]; then
  echo "СТОП: frozen_choices.json не записан — сначала заморозка выбора на val" >&2
  exit 1
fi

for EXP in 21 22 23 24 25 26 27; do
  FIT=$($PY - "$EXP" <<'EOF'
import json, sys
m = json.load(open(f"experiments/exp_{sys.argv[1]}/run_meta.json"))
print(m["fitness"])
EOF
)
  FITBOOK=$($PY - "$EXP" <<'EOF'
import json, sys
m = json.load(open(f"experiments/exp_{sys.argv[1]}/run_meta.json"))
print(m["fitness_book"])
EOF
)
  CONTRACT=$($PY - "$EXP" <<'EOF'
import json, sys
m = json.load(open(f"experiments/exp_{sys.argv[1]}/run_meta.json"))
print(m["contract_dir"])
EOF
)
  if [ -f "experiments/exp_${EXP}/test/UNLOCKED_ONCE.flag" ]; then
    echo "exp_${EXP}: уже вскрыт, пропуск"
    continue
  fi
  echo "===== exp_${EXP}: вскрытие (fitness=$FIT book=$FITBOOK) ====="
  env ALPHA_TARGET_MODE=market ALPHA_MARKET_PROVIDER=imoex ALPHA_BOOK=long \
      "ALPHA_FITNESS_BOOK=$FITBOOK" "ALPHA_FITNESS_METRIC=$FIT" \
      OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 \
      "PYTHONPATH=src:$CONTRACT" "ALPHA_HELPER_DIR=$CONTRACT" \
    $PY scripts/run_stage3.py --exp "$EXP" --library all --combiner equal_rank \
      --book long_only --fitness-book "$FITBOOK" \
    || { echo "exp_${EXP}: stage3 FAILED"; exit 2; }
  if [ ! -f "experiments/exp_${EXP}/champion/test_metrics.json" ]; then
    echo "exp_${EXP}: test_metrics.json НЕ появился — стоп"; exit 3
  fi
  echo "exp_${EXP}: вскрыт, test_metrics.json записан"
done
echo "ГОТОВО: все семь вскрыты"
