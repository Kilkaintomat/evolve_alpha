#!/usr/bin/env bash
# Постран ОДНОГО эксперимента: параметризованная версия scripts/postrun_auto_171819.sh
# без зашитой тройки 17/18/19. Вызывается из scripts/run_alpha.sh сразу после выхода
# процесса эволюции; руками запускается для любого уже досчитанного эксперимента.
#
# Цепочка (порядок обязателен, каждый шаг пишет в experiments/logs/postrun_<N>.log):
#   build_experiment   redis :PORT db0 -> experiments/exp_N/all_elites/ (+ insights.md)
#   plot_evo_children  графики эволюции из живого redis (evo_children, metrics_children)
#   run_stage2         статистические гейты на НЕВИДАННОМ окне допуска 2023-2024 (leak HARD)
#   run_stage3         комбайнер зафиксирован (П-21); холдаут 2025+ ЗАКРЫТ без --open-holdout
#   selection_no_cluster.json   допущенные факторы, иначе фолбэк по топу архива
#   plot_growth_selected        fig_growth_compare_{full,val[,test]}.pdf
#
# ХОЛДАУТ. По умолчанию ЗАКРЫТ: run_stage3 идёт с --skip-holdout, графики строятся без
# тестовой панели, ALPHA_HOLDOUT_OK и ALPHA_PARTITION не выставляются, поэтому
# holdout_lock.sanction_holdout_open не срабатывает. Ключ --open-holdout вскрывает выборку
# 2025+ ОДИН раз на номер эксперимента: маркер experiments/exp_<N>/test/UNLOCKED_ONCE.flag,
# повторное вскрытие того же номера обрывает stage 3. Замок привязан к НОМЕРУ, а не к
# формуле: 2026-07-24 отложенную выборку вскрыли шесть раз, потому что каждый переименованный
# вариант получал свежий маркер. Поэтому номер эксперимента переиспользовать нельзя.
#
# Запуск руками (в tmux, см. /home/kulichenko/trading/CLAUDE.md):
#   tmux new-session -d -s postrun_exp20 \
#     'cd /home/kulichenko/trading/evolve_alpha && bash scripts/postrun_alpha.sh \
#        --exp 20 --objective rank_ic --redis-port 6400 \
#        --contract-dir src/alpha_factors_run/exp20 2>&1 | tee experiments/logs/postrun_20.log'
set -u
B="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"  # корень репо от самого скрипта, без привязки к машине
cd "$B"
PY=.venv/bin/python
log(){ echo "[postrun $(date '+%m-%d %H:%M:%S')] $*"; }

usage(){
  cat <<'EOF'
scripts/postrun_alpha.sh --exp <N> --objective <metric> --redis-port <port>
                         --contract-dir <path> [--run-log <path>]
                         [--open-holdout] [--dry-run]

  --exp N             номер эксперимента (целое): experiments/exp_<N>
  --objective metric    целевая оценка прогона (ALPHA_FITNESS_METRIC для стадий)
  --evaluation-book B    книга целевой оценки прогона, b1 или b2: стадии обязаны
                      считать её так же, как считала эволюция (ALPHA_FITNESS_BOOK)
  --contour C         контур прогона: daily (по умолчанию) или intraday_hour
                      (часовая панель data/panel_hourly, ALPHA_ANNUAL_BARS=2458,
                      B2 top_k=3/n_drop=2 — как выставил run_alpha.sh)
  --redis-port port   порт redis, где лежит архив прогона (db0)
  --contract-dir path контракт прогона (PYTHONPATH и ALPHA_HELPER_DIR стадий)
  --run-log path      лог эволюции для plot_evo_children
                      (по умолчанию experiments/logs/exp_<N>_run.log)
  --gates preset      набор порогов допуска stage-2 (по умолчанию ensemble). Выбран
                      ДО прогонов и одинаков для всех сравниваемых вариантов (П-8);
                      после прогона сверяется с полем gates в stage2_report.json
  --allow-fallback    разрешить запасное правило (топ-15 leak-clean по модулю t),
                      когда набор порогов допускает пусто. Сравнительные прогоны
                      идут БЕЗ него: отчёт получает mode="soft-fallback" и такой
                      вариант из сравнения исключается
  --fit-exclude S     вырез окон прогона (задача В-1), та же строка, что была у
                      эволюции. Стадия 2 собирает из этих окон окно допуска, а ряд
                      FIT для stab9y считает без них. Без ключа окно допуска
                      остаётся прежним (2023-2024), и для прогона с вырезом это
                      МОЛЧАЛИВАЯ ошибка: гейты судили бы по барам, которые
                      эволюция видела
  --fit-exclude-embargo N
                      баров эмбарго с каждой стороны дыры (по умолчанию 0)
  --wf-lookback N     ALPHA_WF_LOOKBACK для стадий (>30); без ключа берётся
                      унаследованное значение, иначе дефолт 100
  --wf-test N         ALPHA_WF_TEST и ALPHA_WF_STEP: длина тест-окна walk-forward;
                      без ключа унаследованное значение, иначе 30
  --open-holdout      вскрыть выборку 2025+ (ОДИН раз на номер эксперимента)
  --no-redis          без живого redis: пропустить выгрузку архива и графики эволюции
                      (они уже есть), стадии читают all_elites с диска. Так работает
                      scripts/reselect.sh; --redis-port тогда не нужен
  --force             не пропускать уже обработанный эксперимент (повторный отбор)
  --stage2-args "..." дополнительные ключи run_stage2.py, например
                      "--tstat-gate 2.5 --fdr-q 0.1" (список: run_stage2.py --help)
  --dry-run           напечатать команды и выйти, ничего не запуская
EOF
}

EXP=""; FIT=""; PORT=""; CONTRACT=""; RUN_LOG=""; OPEN_HOLDOUT=0; DRY=0; FITBOOK="b1"
WF_LOOKBACK=""; WF_TEST=""; GATES="ensemble"; ALLOW_FALLBACK=0; CONTOUR=""
FIT_EXCLUDE=""; FIT_EXCLUDE_EMBARGO=0; NO_REDIS=0; FORCE=0; STAGE2_ARGS=""
while [ $# -gt 0 ]; do
  case "$1" in
    --exp)           EXP="${2:-}"; shift 2 ;;
    --objective|--fitness)       FIT="${2:-}"; shift 2 ;;
    --evaluation-book|--fitness-book)  FITBOOK="${2:-}"; shift 2 ;;
    --contour)       CONTOUR="${2:-}"; shift 2 ;;
    --redis-port)    PORT="${2:-}"; shift 2 ;;
    --contract-dir)  CONTRACT="${2:-}"; shift 2 ;;
    --run-log)       RUN_LOG="${2:-}"; shift 2 ;;
    --gates)         GATES="${2:-}"; shift 2 ;;
    --allow-fallback) ALLOW_FALLBACK=1; shift ;;
    --fit-exclude)   FIT_EXCLUDE="${2:-}"; shift 2 ;;
    --fit-exclude-embargo) FIT_EXCLUDE_EMBARGO="${2:-}"; shift 2 ;;
    --wf-lookback)   WF_LOOKBACK="${2:-}"; shift 2 ;;
    --wf-test)       WF_TEST="${2:-}"; shift 2 ;;
    --open-holdout)  OPEN_HOLDOUT=1; shift ;;
    --no-redis)      NO_REDIS=1; shift ;;
    --force)         FORCE=1; shift ;;
    --stage2-args)   STAGE2_ARGS="${2:-}"; shift 2 ;;
    --dry-run)       DRY=1; shift ;;
    -h|--help)       usage; exit 0 ;;
    *) echo "неизвестный ключ: $1" >&2; usage >&2; exit 2 ;;
  esac
done
[ -n "$EXP" ]      || { echo "нужен --exp <N>" >&2; usage >&2; exit 2; }
[ -n "$FIT" ]      || { echo "нужен --objective <metric>" >&2; usage >&2; exit 2; }
if [ "$NO_REDIS" = 1 ]; then PORT="${PORT:-0}"; fi
[ -n "$PORT" ]     || { echo "нужен --redis-port <port> (или --no-redis)" >&2; usage >&2; exit 2; }
[ -n "$CONTRACT" ] || { echo "нужен --contract-dir <path>" >&2; usage >&2; exit 2; }
case "$EXP" in  ''|*[!0-9]*) echo "--exp: нужно целое, получено '$EXP'" >&2; exit 2 ;; esac
case "$FITBOOK" in b1|b2) : ;; *) echo "--evaluation-book: допустимы b1 и b2, получено '$FITBOOK'" >&2; exit 2 ;; esac
case "$PORT" in ''|*[!0-9]*) echo "--redis-port: нужно целое, получено '$PORT'" >&2; exit 2 ;; esac
[ -n "$RUN_LOG" ] || RUN_LOG="experiments/logs/exp_${EXP}_run.log"
[ "$DRY" = 1 ] || mkdir -p experiments/logs
LOG="experiments/logs/postrun_${EXP}.log"

# Контур intraday_hour: те же переменные, что выставляет run_alpha.sh. При запуске из
# лончера они уже унаследованы; явный ключ нужен самостоятельному вызову постобработки,
# иначе стадии посчитали бы часовой прогон на дневной панели.
CONTOUR="${CONTOUR:-daily}"
case "$CONTOUR" in
  daily) : ;;
  intraday_hour)
    export ALPHA_PANEL_DIR="${ALPHA_PANEL_DIR:-data/panel_hourly}"
    export ALPHA_EVAL_RESAMPLE="${ALPHA_EVAL_RESAMPLE:-1h}"
    export ALPHA_EVAL_LAG="${ALPHA_EVAL_LAG:-decide_t_trade_t1_open}"
    export ALPHA_ANNUAL_BARS="${ALPHA_ANNUAL_BARS:-2458}"
    export ALPHA_B2_TOPK="${ALPHA_B2_TOPK:-3}"
    export ALPHA_B2_NDROP="${ALPHA_B2_NDROP:-2}"
    ;;
  *) echo "--contour: допустимы daily и intraday_hour, получено '$CONTOUR'" >&2; exit 2 ;;
esac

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
# Требования по просадке окна обучения в контуре нет (2026-07-28): переменная
# ALPHA_MAX_MDD убрана вместе с гейтом, просадка остаётся числом в отчёте.
# ALPHA_WF_LOOKBACK / ALPHA_WF_TEST / ALPHA_WF_STEP: `env VAR=val ...` дополняет окружение,
# а не очищает его, поэтому экспортированные run_alpha.sh значения доходят до каждой стадии
# сами. Ключи --wf-lookback / --wf-test делают геометрию ЯВНОЙ для самостоятельного вызова
# этого скрипта, чтобы стадии не разошлись молча с геометрией, на которой считалась целевая оценка.
COMMON_ENV=(
  ALPHA_TARGET_MODE=market
  # Бенчмарк резидуализации из Э-1 (docs/protocol/e1_benchmark_choice.json), тот же, что у
  # эволюции: иначе гейты судили бы фактор по другой цели предсказания.
  ALPHA_MARKET_PROVIDER=imoex
  ALPHA_BOOK=long
  # Книга целевой оценки прогона. Без неё стадии взяли бы значение по умолчанию b1 и
  # пересчитали бы целевую оценку не по той книге, на которой шла эволюция.
  "ALPHA_FITNESS_BOOK=$FITBOOK"
  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
  "PYTHONPATH=src:$CONTRACT"
  "ALPHA_HELPER_DIR=$CONTRACT"
)
# Вырез окон прогона (В-1). Переменная добавляется, ТОЛЬКО если ключ задан: без неё
# стадия 2 считает прежнее окно допуска 2023-2024, и отчёты старых прогонов
# воспроизводятся байт в байт.
if [ -n "$FIT_EXCLUDE" ]; then
  COMMON_ENV+=("ALPHA_FIT_EXCLUDE=$FIT_EXCLUDE"
               "ALPHA_FIT_EXCLUDE_EMBARGO=$FIT_EXCLUDE_EMBARGO")
fi

POST_ERRORS=0
run(){ # запустить стадию (или напечатать её под --dry-run); лог -> $LOG
  if [ "$DRY" = 1 ]; then
    printf '[dry-run]'; printf ' %q' "$@"; printf '\n'
    return 0
  fi
  "$@" >>"$LOG" 2>&1
  local rc=$?
  [ "$rc" = 0 ] || POST_ERRORS=$((POST_ERRORS + 1))
  return "$rc"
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
  if [ "$DRY" != 1 ] && [ "$FORCE" != 1 ] && [ -f "$done_plot" ] \
     && [ -f "experiments/exp_${EXP}/plots/evo_children.png" ]; then
    log "exp_$EXP: постобработка уже выполнена (графики на месте), пропускаю"; return 0
  fi
  logt "===== exp_$EXP (objective=$FIT, redis :$PORT, contract=$CONTRACT) START ====="
  # Геометрия окон печатается такой, какой её увидит tz_walkforward на импорте, чтобы
  # расхождение между целевой оценкой и гейтом было видно в логе, а не всплывало в отчёте.
  logt "exp_$EXP: окна walk-forward: lookback=${ALPHA_WF_LOOKBACK:-100 (дефолт)} test=${ALPHA_WF_TEST:-30 (дефолт)} step=${ALPHA_WF_STEP:-30 (дефолт)}"

  if [ "$NO_REDIS" = 1 ]; then
    [ -d "experiments/exp_${EXP}/all_elites" ] || { log "exp_$EXP: --no-redis, но нет experiments/exp_${EXP}/all_elites"; return 1; }
    logt "exp_$EXP: без redis: архив берётся из all_elites, графики эволюции не перестраиваются"
  else
  logt "exp_$EXP: build_experiment (+ insights.md на каждый фактор)"
  run env "${COMMON_ENV[@]}" "ALPHA_FITNESS_METRIC=$FIT" ALPHA_REDIS_HOST=127.0.0.1 \
      "ALPHA_REDIS_PORT=$PORT" \
      "$PY" scripts/build_experiment.py --exp "$EXP" --redis-db 0 --prefix alpha_factors \
    || { log "exp_$EXP: build FAILED (см. $LOG)"; return 1; }

  # Графики ЭВОЛЮЦИИ по живому redis: evo_children.png (каждый сохранённый ребёнок точкой
  # x=номер y=целевая оценка, невалидные крестом, линия лучшего, воронка валидности) и
  # metrics_children.png (панели метрик по детям).
  logt "exp_$EXP: графики эволюции (evo_children + metrics_children)"
  run env "${COMMON_ENV[@]}" "$PY" scripts/plot_evo_children.py \
      --redis-db 0 --redis-port "$PORT" --prefix alpha_factors --name "exp${EXP}" \
      --run-log "$RUN_LOG" --out "experiments/exp_${EXP}/plots" \
    && log "exp_$EXP: эволюция -> experiments/exp_${EXP}/plots/{evo_children,metrics_children}.png" \
    || log "exp_$EXP: evolution graphs FAILED (см. $LOG)"

  # Метрики по эпохам из живого redis (правило проекта: только этим скриптом). Порт
  # обязателен: значение по умолчанию в скрипте 6392, прогоны живут на 6400+.
  logt "exp_$EXP: графики метрик по эпохам (plot_epoch_metrics)"
  run env "${COMMON_ENV[@]}" "$PY" scripts/plot_epoch_metrics.py \
      --redis-db 0 --redis-port "$PORT" --prefix alpha_factors --name "exp${EXP}" \
      --out "experiments/exp_${EXP}/plots" \
    && log "exp_$EXP: метрики эпох -> experiments/exp_${EXP}/plots" \
    || log "exp_$EXP: plot_epoch_metrics WARN (продолжаю)"
  fi

  # П-8: набор порогов выбран ДО прогонов и одинаков для всех вариантов целевой оценке.
  # Взят ensemble (t>=2.0, DSR>=0.1, FDR q=0.25): research_relaxed (t>=2.0, DSR>=0.5) на
  # exp_20 допустил ноль, а набор порогов, выбираемый по тому, допустил он кого-нибудь или
  # нет, превращает решение в подгонку. Набор ensemble написан ровно для членов ансамбля,
  # а не для одиночного использования фактора, и в этом контуре библиотека собирается
  # именно как ансамбль. Порог переопределяется ключом --gates, и тогда он обязан быть
  # одним и тем же во всех сравниваемых прогонах.
  #
  # Запасное правило (--allow-fallback) с автозапуска снято: сравнительные прогоны идут
  # без него. Оно сортирует по модулю t, а не по знаковой величине, и любой вариант с
  # пометкой mode="soft-fallback" в отчёте из сравнения исключается. Ключ остаётся ручным.
  STAGE2_EXTRA=()
  [ "$ALLOW_FALLBACK" = 1 ] && STAGE2_EXTRA+=(--allow-fallback --fallback-top 15)
  # Ручные пороги поверх набора (scripts/reselect.sh --stage2-args). Строка режется по
  # пробелам: значения порогов это числа, кавычки не нужны.
  if [ -n "$STAGE2_ARGS" ]; then
    read -r -a _s2 <<< "$STAGE2_ARGS"; STAGE2_EXTRA+=("${_s2[@]}")
  fi
  STAGE2_NOTE=""
  [ "$ALLOW_FALLBACK" = 1 ] && STAGE2_NOTE="$STAGE2_NOTE; ВНИМАНИЕ: включено запасное правило, прогон не сравним с остальными вариантами"
  if [ -n "$FIT_EXCLUDE" ]; then
    STAGE2_WINDOW="окне допуска из вырезанных окон (В-1.5/В-1.6)"
  else
    STAGE2_WINDOW="невиданном окне допуска 2023-2024"
  fi
  logt "exp_$EXP: run_stage2 — гейты на $STAGE2_WINDOW (leak HARD; набор порогов $GATES, зафиксирован до прогонов; допуск по |t_NW| с поправкой на множественность по числу программ)$STAGE2_NOTE"
  run env "${COMMON_ENV[@]}" "ALPHA_FITNESS_METRIC=$FIT" ALPHA_STAGE2_BOOK=topk \
      "$PY" scripts/run_stage2.py --exp "$EXP" --gates "$GATES" --book long_only \
      ${STAGE2_EXTRA[@]+"${STAGE2_EXTRA[@]}"} \
    || log "exp_$EXP: stage2 WARN (продолжаю)"
  # Набор strong пишет отчёт под своим именем (run_stage2.py: report_stem), а шаг отбора и
  # стадия 3 читают stage2_report.json. Если канонического отчёта нет, им становится этот.
  if [ "$DRY" != 1 ] && [ ! -f "experiments/exp_${EXP}/stage2_report.json" ] \
     && [ -f "experiments/exp_${EXP}/stage2_report_strong.json" ]; then
    cp "experiments/exp_${EXP}/stage2_report_strong.json" "experiments/exp_${EXP}/stage2_report.json"
    [ -f "experiments/exp_${EXP}/stage2_report_strong.md" ] && \
      cp "experiments/exp_${EXP}/stage2_report_strong.md" "experiments/exp_${EXP}/stage2_report.md"
  fi

  # П-8, третье действие: набор порогов из скрипта сверяется с полем gates в отчёте. В
  # прошлых прогонах скрипт передавал ensemble, а отчёты записывали research_relaxed, то
  # есть сценарий в репозитории не воспроизводил артефакты.
  if [ "$DRY" != 1 ] && [ -f "experiments/exp_${EXP}/stage2_report.json" ]; then
    REPORT_GATES=$("$PY" -c "import json,sys;print(json.load(open(sys.argv[1])).get('gates',''))" \
                   "experiments/exp_${EXP}/stage2_report.json" 2>/dev/null || echo "")
    REPORT_MODE=$("$PY" -c "import json,sys;print(json.load(open(sys.argv[1])).get('mode',''))" \
                  "experiments/exp_${EXP}/stage2_report.json" 2>/dev/null || echo "")
    if [ "$REPORT_GATES" != "$GATES" ]; then
      logt "exp_$EXP: ОШИБКА П-8: скрипт передал набор порогов '$GATES', отчёт записал '$REPORT_GATES'"
      return 1
    fi
    [ "$REPORT_MODE" = "soft-fallback" ] && \
      logt "exp_$EXP: отчёт помечен mode=soft-fallback — прогон исключается из сравнения вариантов (П-8)"
  fi

  if [ "$OPEN_HOLDOUT" = 1 ]; then
    logt "exp_$EXP: run_stage3 — фиксированный комбайнер + ОДНОКРАТНОЕ вскрытие TEST 2025+"
    run env "${COMMON_ENV[@]}" "ALPHA_FITNESS_METRIC=$FIT" \
        "$PY" scripts/run_stage3.py --exp "$EXP" --library all --combiner equal_rank --book long_only \
        --evaluation-book "$FITBOOK" \
      || log "exp_$EXP: stage3 WARN (продолжаю)"
  else
    logt "exp_$EXP: run_stage3 — фиксированный комбайнер, холдаут 2025+ закрыт (--skip-holdout)"
    run env "${COMMON_ENV[@]}" "ALPHA_FITNESS_METRIC=$FIT" \
        "$PY" scripts/run_stage3.py --exp "$EXP" --library all --combiner equal_rank --book long_only \
        --evaluation-book "$FITBOOK" --skip-holdout \
      || log "exp_$EXP: stage3 WARN (продолжаю)"
  fi

  logt "exp_$EXP: selection_no_cluster.json (допущенные факторы, иначе топ архива)"
  if [ "$DRY" = 1 ]; then
    printf '[dry-run]'; printf ' %q' env "${COMMON_ENV[@]}" "$PY" - "$EXP" "$FIT" "$GATES" "$FITBOOK"
    printf ' <<selection_no_cluster.json>>\n'
  else
    env "${COMMON_ENV[@]}" "$PY" - "$EXP" "$FIT" "$GATES" "$FITBOOK" >>"$LOG" 2>&1 <<'PY'
import json, sys, pathlib
n, fit, gates, fitbook = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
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
    # Подпись прогона. Поле book раньше было зашито строкой "long_only" независимо от
    # ключей, поэтому прогон на бета-нейтральной книге получал метаданные, утверждающие
    # обратное, и досье факторов (scripts/export_selected.py читает подпись отсюда)
    # повторяли ошибку в каждом файле. Теперь книга целевой оценки идёт отдельным полем,
    # а book описывает книгу ЧЕМПИОНА стадии 3, которая от неё не зависит.
    (d / "selection_no_cluster.json").write_text(json.dumps(
        {"exp": int(n), "fitness_metric": fit, "fitness_book": fitbook,
         "book": "long_only", "target_mode": "market", "stage2_book": "topk",
         "stage2_gates": gates, "no_cluster": True,
         "admitted": ids, "n_admitted": len(ids)}, indent=2, ensure_ascii=False))
    print(f"selection: {len(ids)} допущенных факторов")
else:
    print("selection: пусто — графики пойдут по фолбэку топ-5 архива по целевой оценке")
PY
    # Ноль допущенных не ошибка постобработки, но без явной строки в логе запуска человек
    # принимает запасные графики топ-5 архива за отбор (дымовой прогон exp_990, 20.10).
    if [ ! -f "experiments/exp_${EXP}/selection_no_cluster.json" ]; then
      logt "exp_$EXP: ВНИМАНИЕ: стадия 2 допустила 0 факторов. Досье и бэктест смеси пропускаются, графики роста показывают топ-5 архива по целевой оценке, это НЕ отбор"
    fi
  fi

  # Досье на каждый отобранный фактор: код, объединённая карта метрик, вердикты гейтов,
  # обоснование мутации, цепочка предков с их кодом, диф от родителя. Redis прогона ещё
  # поднят, поэтому предки, вытесненные из архива, тоже попадают в дифы.
  logt "exp_$EXP: досье отобранных факторов -> experiments/exp_$EXP/selected"
  if [ -f "experiments/exp_${EXP}/selection_no_cluster.json" ] || [ "$DRY" = 1 ]; then
    EXPORT_REDIS=(--redis-port "$PORT" --redis-db 0 --prefix alpha_factors)
    [ "$NO_REDIS" = 1 ] && EXPORT_REDIS=()
    run env "${COMMON_ENV[@]}" "$PY" scripts/export_selected.py --exp "$EXP" \
        ${EXPORT_REDIS[@]+"${EXPORT_REDIS[@]}"} \
      || log "exp_$EXP: export_selected WARN (продолжаю)"
  else
    log "exp_$EXP: досье пропущено: допущенных нет"
  fi

  # Бэктест композита допущенных факторов (scripts/backtest.py, k=3/n_drop=2). Окна 2025+
  # требуют партиции test, поэтому без --open-holdout строится только val; с ним все пять.
  BT_WINDOWS="val"
  [ "$OPEN_HOLDOUT" = 1 ] && BT_WINDOWS="full,val,w202501,w202601,w202603"
  logt "exp_$EXP: бэктест composite (окна $BT_WINDOWS) -> experiments/exp_${EXP}/backtest"
  if [ -d "experiments/exp_${EXP}/selected" ] || [ "$DRY" = 1 ]; then
    run env "${COMMON_ENV[@]}" "$PY" scripts/backtest.py --exp "$EXP" \
        --panel "${ALPHA_PANEL_DIR:-data/panel_ready_v2}" --windows "$BT_WINDOWS" \
        --out "experiments/exp_${EXP}/backtest" \
      || log "exp_$EXP: backtest WARN (продолжаю)"
  else
    log "exp_$EXP: бэктест смеси пропущен: досье отобранных нет"
  fi

  # Равновзвешенный лонг-шорт портфель (вариант finale) на допущенных альфах: ежемесячный отбор альф по ICIR, лонг-шорт 10/10,
  # постоянный капитал, комиссия и лимит сделки из configs/variants/finale.yaml. Это основные
  # метрики для кванта; тест 2025+ здесь не читается, показ VAL пишется в val_views.jsonl.
  if [ -f "experiments/exp_${EXP}/selection_no_cluster.json" ] || [ "$DRY" = 1 ]; then
    logt "exp_$EXP: равновзвешенный лонг-шорт портфель (finale) -> experiments/exp_${EXP}/finale"
    run env "${COMMON_ENV[@]}" "$PY" scripts/stage_finale.py --exp "$EXP" \
      && log "exp_$EXP: равновзвешенный лонг-шорт портфель -> experiments/exp_${EXP}/finale/{metrics.csv,finale.png}" \
      || log "exp_$EXP: finale WARN (продолжаю, см. $LOG)"
  else
    log "exp_$EXP: равновзвешенный лонг-шорт портфель пропущен: допущенных нет"
  fi

  # Growth-графики: на val (и на test при --open-holdout) топ-5 допущенных факторов ярко,
  # смесь всех допущенных жирно, остальные бледно; плюс RUONIA/IMOEX. То же для full.
  logt "exp_$EXP: growth-графики (топ-5 ярко + смесь жирно + прочие бледно)"
  if [ "$OPEN_HOLDOUT" = 1 ]; then
    run env "${COMMON_ENV[@]}" ALPHA_HOLDOUT_OK=1 ALPHA_PARTITION=test \
        "$PY" scripts/plot_growth_selected.py --exp "$EXP" --objective "$FIT" \
        --include-holdout --out "experiments/exp_${EXP}/plots" \
      && log "exp_$EXP: графики -> experiments/exp_${EXP}/plots/fig_growth_compare_{full,val,test}.pdf" \
      || log "exp_$EXP: plots FAILED (см. $LOG)"
  else
    run env "${COMMON_ENV[@]}" \
        "$PY" scripts/plot_growth_selected.py --exp "$EXP" --objective "$FIT" \
        --out "experiments/exp_${EXP}/plots" \
      && log "exp_$EXP: графики -> experiments/exp_${EXP}/plots/fig_growth_compare_{full,val}.pdf" \
      || log "exp_$EXP: plots FAILED (см. $LOG)"
  fi

  run env "${COMMON_ENV[@]}" "$PY" scripts/report_run.py --exp "$EXP" \
    || log "exp_$EXP: отчёт не сформирован, см. $LOG"
  logt "===== exp_$EXP DONE; stages with errors: $POST_ERRORS ====="
  [ "$POST_ERRORS" = 0 ]
}

postrun_one
