#!/usr/bin/env bash
# Стадия 2 на вырезе для exp_907/908 (docs/protocol/exp907_cv_cutout_evolution.md §7 п.6).
# Считающий пресет strong; ensemble рядом как диагностика голодания, в отчёт кампании не идёт.
set -u
cd ~/pavel/evolve_alpha || exit 1
for e in 907 908; do
  SPEC=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['fit_exclude']['spec'])" "experiments/exp_$e/run_meta.json") || exit 1
  echo "=== exp_$e: вырез $(echo "$SPEC" | tr ',' '\n' | wc -l) окон"
  for g in strong ensemble; do
    echo "=== exp_$e / $g / старт $(date '+%H:%M:%S')"
    ALPHA_FIT_EXCLUDE="$SPEC" ALPHA_FIT_EXCLUDE_EMBARGO=2 ALPHA_FITNESS_END=2022-12-31 \
    ALPHA_B2_TOPK=3 ALPHA_B2_NDROP=2 TMPDIR=$HOME/pavel/tmp \
    PYTHONPATH=src .venv/bin/python scripts/run_stage2.py --exp "$e" --gates "$g" \
      > "experiments/logs/exp${e}_stage2_${g}.log" 2>&1
    echo "=== exp_$e / $g / код возврата $? / конец $(date '+%H:%M:%S')"
    tail -2 "experiments/logs/exp${e}_stage2_${g}.log"
  done
done
echo "=== ВСЁ ГОТОВО $(date '+%H:%M:%S')"
