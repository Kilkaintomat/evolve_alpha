#!/usr/bin/env bash
# Постран ОДНОГО эксперимента: параметризованная версия scripts/postrun_auto_171819.sh
# без зашитой тройки 17/18/19. Вызывается из scripts/run_alpha.sh сразу после выхода
# процесса эволюции; руками запускается для любого уже досчитанного эксперимента.
#
# Цепочка (порядок обязателен, каждый шаг пишет в experiments/logs/postrun_<N>.log):
#   build_experiment   redis :PORT db0 -> experiments/exp_N/all_elites/ (+ insights.md)
#   plot_evo_children  графики эволюции из живого redis (evo_children, metrics_children)
#   run_stage2         статистические гейты на НЕВИДАННОМ VAL 2022-2023 (leak-check HARD)
#   run_stage3         комбайнер на VAL; холдаут 2024+ ЗАКРЫТ, если не задан --open-holdout
#   selection_no_cluster.json   допущенные факторы, иначе фолбэк по топу архива
#   plot_growth_selected        fig_growth_compare_{full,val[,test]}.pdf
#
# ХОЛДАУТ. По умолчанию ЗАКРЫТ: run_stage3 идёт с --skip-holdout, графики строятся без
# тестовой панели, ALPHA_HOLDOUT_OK и ALPHA_PARTITION не выставляются, поэтому
# holdout_lock.sanction_holdout_open не срабатывает. Ключ --open-holdout вскрывает выборку
# 2024+ ОДИН раз на номер эксперимента: маркер experiments/exp_<N>/test/UNLOCKED_ONCE.flag,
# повторное вскрытие того же номера обрывает stage 3. Замок привязан к НОМЕРУ, а не к
# формуле: 2026-07-24 выборку 2024+ вскрыли шесть раз, потому что каждый переименованный
# вариант получал свежий маркер. Поэтому номер эксперимента переиспользовать нельзя.
#
# Запуск руками (в tmux, см. /home/kulichenko/trading/CLAUDE.md):
#   tmux new-session -d -s postrun_exp20 \
#     'cd /home/kulichenko/trading/evolve_alpha && bash scripts/postrun_alpha.sh \
#        --exp 20 --fitness rank_ic --redis-port 6400 \
#        --contract-dir src/alpha_factors_run/exp20 2>&1 | tee experiments/logs/postrun_20.log'
set -u
B=/home/kulichenko/trading/evolve_alpha
cd "$B"
PY=.venv/bin/python
log(){ echo "[postrun $(date '+%m-%d %H:%M:%S')] $*"; }

usage(){
  cat <<'EOF'
scripts/postrun_alpha.sh --exp <N> --fitness <metric> --redis-port <port>
                         --contract-dir <path> [--run-log <path>]
                         [--block-consistency] [--open-holdout] [--dry-run]

  --exp N             номер эксперимента (целое): experiments/exp_<N>
  --fitness metric    фитнес прогона (ALPHA_FITNESS_METRIC для стадий)
  --redis-port port   порт redis, где лежит архив прогона (db0)
  --contract-dir path контракт прогона (PYTHONPATH и ALPHA_HELPER_DIR стадий)
  --run-log path      лог эволюции для plot_evo_children
                      (по умолчанию experiments/logs/exp_<N>_run.log)
  --block-consistency жёсткий гейт устойчивости по тест-окнам отбора: доля окон в
                      плюсе >= ALPHA_BLOCK_POS_MIN, худшая просадка внутри окна
                      <= ALPHA_WORST_BLOCK_MDD. С автозапуска снят 2026-07-28:
                      на отборе 2022-2023 у всех 194 кандидатов exp_20 самая
                      глубокая просадка приходится на одно окно
                      2022-01-03..2022-03-29, порог по умолчанию 0.35 пропускает
                      2% кандидатов, порог 0.55 пропускает всех. Перед
                      использованием задайте ALPHA_WORST_BLOCK_MDD осознанно
  --wf-lookback N     ALPHA_WF_LOOKBACK для стадий (>30); без ключа берётся
                      унаследованное значение, иначе дефолт 100
  --wf-test N         ALPHA_WF_TEST и ALPHA_WF_STEP: длина тест-окна гейта
                      устойчивости; без ключа унаследованное значение, иначе 30
  --open-holdout      вскрыть выборку 2024+ (ОДИН раз на номер эксперимента)
  --dry-run           напечатать команды и выйти, ничего не запуская
EOF
}

EXP=""; FIT=""; PORT=""; CONTRACT=""; RUN_LOG=""; OPEN_HOLDOUT=0; DRY=0
BLOCK_CONSISTENCY=0; WF_LOOKBACK=""; WF_TEST=""
# λ фитнеса tk_pnl_ulcer. run_alpha.sh передаёт его ключом, чтобы эволюция и стадии
# постобработки считали по ОДНОМУ значению; при самостоятельном вызове берётся из
# окружения, иначе 12.4 (калибровка на 158 сидах, exp_16).
ULCER_LAMBDA="${ALPHA_ULCER_LAMBDA:-12.4}"
while [ $# -gt 0 ]; do
  case "$1" in
    --exp)           EXP="${2:-}"; shift 2 ;;
    --fitness)       FIT="${2:-}"; shift 2 ;;
    --redis-port)    PORT="${2:-}"; shift 2 ;;
    --contract-dir)  CONTRACT="${2:-}"; shift 2 ;;
    --run-log)       RUN_LOG="${2:-}"; shift 2 ;;
    --block-consistency) BLOCK_CONSISTENCY=1; shift ;;
    --wf-lookback)   WF_LOOKBACK="${2:-}"; shift 2 ;;
    --wf-test)       WF_TEST="${2:-}"; shift 2 ;;
    --ulcer-lambda)  ULCER_LAMBDA="${2:-}"; shift 2 ;;
    --open-holdout)  OPEN_HOLDOUT=1; shift ;;
    --dry-run)       DRY=1; shift ;;
    -h|--help)       usage; exit 0 ;;
    *) echo "неизвестный ключ: $1" >&2; usage >&2; exit 2 ;;
  esac
done
[ -n "$EXP" ]      || { echo "нужен --exp <N>" >&2; usage >&2; exit 2; }
[ -n "$FIT" ]      || { echo "нужен --fitness <metric>" >&2; usage >&2; exit 2; }
[ -n "$PORT" ]     || { echo "нужен --redis-port <port>" >&2; usage >&2; exit 2; }
[ -n "$CONTRACT" ] || { echo "нужен --contract-dir <path>" >&2; usage >&2; exit 2; }
case "$EXP" in  ''|*[!0-9]*) echo "--exp: нужно целое, получено '$EXP'" >&2; exit 2 ;; esac
case "$PORT" in ''|*[!0-9]*) echo "--redis-port: нужно целое, получено '$PORT'" >&2; exit 2 ;; esac
[ -n "$RUN_LOG" ] || RUN_LOG="experiments/logs/exp_${EXP}_run.log"
[ "$DRY" = 1 ] || mkdir -p experiments/logs
LOG="experiments/logs/postrun_${EXP}.log"

# Явная геометрия окон перебивает унаследованную. Валидация та же, что в run_alpha.sh:
# VAL_LEN=30 зашит в src/foundation/tz_walkforward.py:29, MINI_TRAIN = lookback - 30.
if [ -n "$WF_LOOKBACK" ]; then
  case "$WF_LOOKBACK" in ''|*[!0-9]*) echo "--wf-lookback: нужно целое, получено '$WF_LOOKBACK'" >&2; exit 2 ;; esac
  [ "$WF_LOOKBACK" -gt 30 ] || { echo "--wf-lookback=$WF_LOOKBACK: должно быть строго больше 30 (VAL_LEN=30)" >&2; exit 2; }
  export ALPHA_WF_LOOKBACK="$WF_LOOKBACK"
fi
if [ -n "$WF_TEST" ]; then
  case "$WF_TEST" in ''|*[!0-9]*) echo "--wf-test: нужно целое, получено '$WF_TEST'" >&2; exit 2 ;; esac
  [ "$WF_TEST" -ge 1 ] || { echo "--wf-test=$WF_TEST: нужно целое >= 1" >&2; exit 2; }
  export ALPHA_WF_TEST="$WF_TEST" ALPHA_WF_STEP="$WF_TEST"
fi

# Общее окружение стадий. PYTHONPATH=src:$CONTRACT резолвит и `from helper import *`,
# и `from seed_pools.ops import ...` альфа-факторов пула; ALPHA_HELPER_DIR направляет офлайн-стадии
# (run_stage2, run_stage3, plot_growth_selected) на helper ЭТОГО прогона, а не на
# src/alpha_factors, где ре-экспорта пуловых операторов нет.
# ALPHA_MAX_MDD=0.40 (2026-07-24): потолок просадки на fit-спане поднят с голодного 0.20 до
# 0.40. За 2014-2021 сам индекс MOEX падал примерно на 33% (COVID 2020), поэтому long-only
# книга из 10 имён штатно уходит глубже 20%, и жёсткий 0.20 резал адекватные факторы
# независимо от предсказательной силы. Качество даёт статистическая батарея (t>=2.0 на
# невиданном VAL, FDR<=0.10, DSR>=0.5, PBO<0.5), просадка остаётся санитарным потолком.
# ALPHA_WF_LOOKBACK / ALPHA_WF_TEST / ALPHA_WF_STEP: `env VAR=val ...` дополняет окружение,
# а не очищает его, поэтому экспортированные run_alpha.sh значения доходят до каждой стадии
# сами. Ключи --wf-lookback / --wf-test делают геометрию ЯВНОЙ для самостоятельного вызова
# этого скрипта: иначе --block-consistency судил бы кандидата на дефолтных 30-барных окнах,
# молча разойдясь с той геометрией, на которой считался фитнес.
COMMON_ENV=(
  ALPHA_TARGET_MODE=ruonia_excess
  ALPHA_BOOK=long
  "ALPHA_ULCER_LAMBDA=$ULCER_LAMBDA"
  ALPHA_GATE_START=2022-01-01
  ALPHA_GATE_END=2023-12-31
  ALPHA_MAX_MDD=0.40
  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
  "PYTHONPATH=src:$CONTRACT"
  "ALPHA_HELPER_DIR=$CONTRACT"
)

run(){ # запустить стадию (или напечатать её под --dry-run); лог -> $LOG
  if [ "$DRY" = 1 ]; then
    printf '[dry-run]'; printf ' %q' "$@"; printf '\n'
    return 0
  fi
  "$@" >>"$LOG" 2>&1
}

# То же сообщение в stdout и в лог стадии. Под --dry-run в файл ничего не пишется:
# сухой прогон не создаёт ни одного файла.
logt(){ if [ "$DRY" = 1 ]; then log "$@"; else log "$@" | tee -a "$LOG"; fi; }

postrun_one(){
  # Идемпотентность: полная постобработка заканчивается графиками роста и графиками эволюции.
  # Если оба на месте, эксперимент уже обработан: перезапуск не переделывает stage2/stage3
  # и не бьётся о однократный замок холдаута. Маркер зависит от режима: без --open-holdout
  # plot_growth_selected не рисует тестовую панель, поэтому fig_growth_compare_test.pdf не
  # появляется никогда и маркером служит fig_growth_compare_val.pdf.
  local done_plot="experiments/exp_${EXP}/plots/fig_growth_compare_val.pdf"
  [ "$OPEN_HOLDOUT" = 1 ] && done_plot="experiments/exp_${EXP}/plots/fig_growth_compare_test.pdf"
  if [ "$DRY" != 1 ] && [ -f "$done_plot" ] \
     && [ -f "experiments/exp_${EXP}/plots/evo_children.png" ]; then
    log "exp_$EXP: постобработка уже выполнена (графики на месте), пропускаю"; return 0
  fi
  logt "===== exp_$EXP (fitness=$FIT, redis :$PORT, contract=$CONTRACT) START ====="
  # Геометрия окон печатается такой, какой её увидит tz_walkforward на импорте, чтобы
  # расхождение между фитнесом и гейтом было видно в логе, а не всплывало в отчёте.
  logt "exp_$EXP: окна walk-forward: lookback=${ALPHA_WF_LOOKBACK:-100 (дефолт)} test=${ALPHA_WF_TEST:-30 (дефолт)} step=${ALPHA_WF_STEP:-30 (дефолт)}; block-consistency=$BLOCK_CONSISTENCY"

  logt "exp_$EXP: build_experiment (+ insights.md на каждый фактор)"
  run env "${COMMON_ENV[@]}" "ALPHA_FITNESS_METRIC=$FIT" ALPHA_REDIS_HOST=127.0.0.1 \
      "ALPHA_REDIS_PORT=$PORT" \
      "$PY" scripts/build_experiment.py --exp "$EXP" --redis-db 0 --prefix alpha_factors \
    || { log "exp_$EXP: build FAILED (см. $LOG)"; return 1; }

  # Графики ЭВОЛЮЦИИ по живому redis: evo_children.png (каждый сохранённый ребёнок точкой
  # x=номер y=фитнес, невалидные крестом, линия лучшего, воронка валидности) и
  # metrics_children.png (панели метрик по детям).
  logt "exp_$EXP: графики эволюции (evo_children + metrics_children)"
  run env "${COMMON_ENV[@]}" "$PY" scripts/plot_evo_children.py \
      --redis-db 0 --redis-port "$PORT" --prefix alpha_factors --name "exp${EXP}" \
      --run-log "$RUN_LOG" --out "experiments/exp_${EXP}/plots" \
    && log "exp_$EXP: эволюция -> experiments/exp_${EXP}/plots/{evo_children,metrics_children}.png" \
    || log "exp_$EXP: evolution graphs FAILED (см. $LOG)"

  # research_relaxed = реальная планка значимости, чтобы проходили адекватные факторы, а не
  # шум: NW t-stat >= 2.0, Deflated-Sharpe >= 0.5, Benjamini-Hochberg FDR q <= 0.10,
  # rank-autocorr >= 0.7 — ПОВЕРХ безусловных жёстких гейтов (leak-check, согласованность на
  # fit-спане, потолок просадки, устойчивость знака IC). Набор ensemble (t>=1.0/DSR>=0.1/
  # FDR 0.25) оказался слишком мягким. Если строгие гейты допускают НОЛЬ (клоново-разреженный
  # архив умеет голодать), включается фолбэк: топ-15 leak-clean, прибыльных на fit,
  # низкооборотных факторов по NW t-stat — отфильтрованная по качеству библиотека, не мусор
  # и никогда не пустая. Отчёт помечает фолбэк отдельно.
  # --block-consistency добавляется при --walkforward: кандидат обязан выйти в плюс
  # минимум на ALPHA_BLOCK_POS_MIN доле тест-окон отбора и не проседать глубже
  # ALPHA_WORST_BLOCK_MDD ни в одном окне. Геометрия окна берётся из ALPHA_WF_TEST /
  # ALPHA_WF_STEP, которые выставил run_alpha.sh.
  STAGE2_EXTRA=()
  [ "$BLOCK_CONSISTENCY" = 1 ] && STAGE2_EXTRA+=(--block-consistency)
  logt "exp_$EXP: run_stage2 — гейты на невиданном VAL 2022-2023 (leak HARD; research_relaxed t>=2.0/DSR>=0.5/FDR<=0.10; leak-clean фолбэк если пусто)${BLOCK_CONSISTENCY:+; block-consistency по тест-окнам}"
  run env "${COMMON_ENV[@]}" "ALPHA_FITNESS_METRIC=$FIT" ALPHA_STAGE2_BOOK=topk \
      "$PY" scripts/run_stage2.py --exp "$EXP" --gates research_relaxed --book long_only \
      --allow-fallback --fallback-top 15 "${STAGE2_EXTRA[@]}" \
    || log "exp_$EXP: stage2 WARN (продолжаю)"

  if [ "$OPEN_HOLDOUT" = 1 ]; then
    logt "exp_$EXP: run_stage3 — комбайнер на VAL + ОДНОКРАТНОЕ вскрытие TEST 2024+"
    run env "${COMMON_ENV[@]}" "ALPHA_FITNESS_METRIC=$FIT" \
        "$PY" scripts/run_stage3.py --exp "$EXP" --no-cluster --combiner auto --book long_only \
      || log "exp_$EXP: stage3 WARN (продолжаю)"
  else
    logt "exp_$EXP: run_stage3 — комбайнер на VAL, холдаут 2024+ закрыт (--skip-holdout)"
    run env "${COMMON_ENV[@]}" "ALPHA_FITNESS_METRIC=$FIT" \
        "$PY" scripts/run_stage3.py --exp "$EXP" --no-cluster --combiner auto --book long_only \
        --skip-holdout \
      || log "exp_$EXP: stage3 WARN (продолжаю)"
  fi

  logt "exp_$EXP: selection_no_cluster.json (допущенные факторы, иначе топ архива)"
  if [ "$DRY" = 1 ]; then
    printf '[dry-run]'; printf ' %q' env "${COMMON_ENV[@]}" "$PY" - "$EXP" "$FIT"
    printf ' <<selection_no_cluster.json>>\n'
  else
    env "${COMMON_ENV[@]}" "$PY" - "$EXP" "$FIT" >>"$LOG" 2>&1 <<'PY'
import json, sys, pathlib
n, fit = sys.argv[1], sys.argv[2]
d = pathlib.Path(f"experiments/exp_{n}")
elites = {p.name for p in (d / "all_elites").glob("*/")}
ids = []
s2p = d / "stage2_report.json"
if s2p.exists():
    s2 = json.loads(s2p.read_text())
    for key in ("library", "admitted", "hard_admitted"):
        for e in (s2.get(key) or []):
            sid = (e.get("id") or e.get("short_id")) if isinstance(e, dict) else e
            if sid and str(sid) in elites and str(sid) not in ids:
                ids.append(str(sid))
        if ids:
            break
if ids:
    (d / "selection_no_cluster.json").write_text(json.dumps(
        {"exp": int(n), "fitness_metric": fit, "book": "long_only",
         "target_mode": "ruonia_excess", "stage2_book": "topk", "stage2_gates": "research_relaxed",
         "no_cluster": True, "admitted": ids, "n_admitted": len(ids)}, indent=2))
    print(f"selection: {len(ids)} допущенных факторов")
else:
    print("selection: пусто — графики пойдут по фолбэку топ-5 архива по фитнесу")
PY
  fi

  # Growth-графики: на val (и на test при --open-holdout) топ-5 допущенных факторов ярко,
  # смесь всех допущенных жирно, остальные бледно; плюс RUONIA/IMOEX. То же для full.
  logt "exp_$EXP: growth-графики (топ-5 ярко + смесь жирно + прочие бледно)"
  if [ "$OPEN_HOLDOUT" = 1 ]; then
    run env "${COMMON_ENV[@]}" ALPHA_HOLDOUT_OK=1 ALPHA_PARTITION=test \
        "$PY" scripts/plot_growth_selected.py --exp "$EXP" --fitness "$FIT" \
        --include-holdout --out "experiments/exp_${EXP}/plots" \
      && log "exp_$EXP: графики -> experiments/exp_${EXP}/plots/fig_growth_compare_{full,val,test}.pdf" \
      || log "exp_$EXP: plots FAILED (см. $LOG)"
  else
    run env "${COMMON_ENV[@]}" \
        "$PY" scripts/plot_growth_selected.py --exp "$EXP" --fitness "$FIT" \
        --out "experiments/exp_${EXP}/plots" \
      && log "exp_$EXP: графики -> experiments/exp_${EXP}/plots/fig_growth_compare_{full,val}.pdf" \
      || log "exp_$EXP: plots FAILED (см. $LOG)"
  fi

  logt "===== exp_$EXP DONE ====="
}

postrun_one
