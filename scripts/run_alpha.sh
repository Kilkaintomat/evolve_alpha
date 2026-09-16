#!/usr/bin/env bash
# Единственный лончер эволюции альфа-факторов. Запускает ОДИН прогон: сборка контракта
# задачи, redis, эволюция, постобработка. Параметры прогона задаются ключами командной
# строки, а при их отсутствии скрипт спрашивает их в диалоге.
#
# Скрипт сам создаёт detached-сессию tmux и перезапускается внутри неё (правило проекта в
# /home/kulichenko/trading/CLAUDE.md). Пользователь выполняет одну команду в любом shell;
# эволюция и постобработка живут в сессии alpha_<name> и переживают разрыв SSH. Режима
# работы в переднем плане нет; --dry-run и --help работают без tmux.
#
# Что делает внутри сессии:
#   1. build_run_contract.py собирает src/alpha_factors_run/<name> из src/alpha_factors и
#      пула альфа-факторов (контракт на прогон: helper.py/validate.py/context.py копируются
#      байт-в-байт с проверкой sha256, ре-экспорт пуловых операторов живёт в самом
#      src/alpha_factors/helper.py с 2026-08-13);
#   2. поднимает отдельный redis на свободном порту 6400..6499 в .redis_runtime_<name>;
#   3. запускает src/gigaevo_core/run.py и ждёт его PID (без опроса pgrep);
#   4. вызывает scripts/postrun_alpha.sh: архив, гейты, комбайнер, отбор, графики.
#
# Два способа запуска:
#   scripts/run_alpha.sh --name exp30          # дефолты exp_22: f2_ic, b1, 100 эпох, alpha_448
#   scripts/run_alpha.sh --name exp30 --model google/gemini-3.1-flash-lite \
#     --epochs 100 --candidates 40 --parallel 25 --fitness ic
set -u
B="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"  # корень репо от самого скрипта, без привязки к машине
cd "$B"
PYBIN=.venv/bin/python
# Двоичный redis-server. Его даёт пакет redislite, который уже есть в requirements.lock.txt,
# поэтому у собственного venv репозитория он лежит в .venv/bin. Прежний путь вёл в СОСЕДНИЙ
# репозиторий (../evolve_strategies/gigaevo_env), то есть работал только там, где рядом лежит
# чужое дерево: в свежем клоне лончер падал на предполётной проверке. Порядок поиска:
# явная переменная, свой venv, историческое место.
if [ -n "${ALPHA_REDIS_SERVER:-}" ]; then
  RS="$ALPHA_REDIS_SERVER"
elif [ -x "$B/.venv/bin/redis-server" ]; then
  RS="$B/.venv/bin/redis-server"
else
  RS="$B/../evolve_strategies/gigaevo_env/bin/redis-server"
fi
# Панель, на которой будет считаться фитнес: то же значение по умолчанию, что и в
# src/foundation/panel_loader.py. Нужно паспорту прогона, чтобы отпечаток брался с тех
# самых файлов, которые прочитает симуляция.
PANEL_DIR="${ALPHA_PANEL_DIR:-data/panel}"
log(){ echo "[run_alpha $(date '+%m-%d %H:%M:%S')] $*"; }
die(){ echo "FATAL: $*" >&2; exit 1; }

usage(){
  cat <<'EOF'
scripts/run_alpha.sh [--name <expN|N>] [--model <vendor/model>] [--epochs <N>]
                     [--candidates <N>] [--parallel <N>] [--fitness <metric>]
                     [--seeds <pool>] [--dags <N>] [--contour <daily|intraday_hour>]
                     [--open-holdout] [--resume] [--dry-run] [--help]

Запускается один прогон. Значения по умолчанию повторяют эталонный прогон exp_22
(experiments/exp_22/run_meta.json). В терминале недостающие ключи спрашиваются в диалоге
с этими дефолтами; при запуске из другого скрипта или из cron пропущенный ключ молча
берёт дефолт. Обязателен только --name.

  --name expN|N     номер прогона; стадии постобработки принимают --exp <int>, поэтому
                    имя обязано быть числом (папка experiments/exp_<N>)
  --model id        любой OpenRouter model id; уходит в ALPHA_LLM_MODEL (llm=openrouter);
                    по умолчанию google/gemini-3.1-flash-lite
  --epochs N        max_generations (по умолчанию 100)
  --candidates N    max_mutations_per_generation (по умолчанию 40)
  --parallel N      engine_config.max_in_flight (по умолчанию 25)
  --fitness metric  фитнес прогона, по умолчанию ic (= f2_ic); набор берётся из
                    src/alpha_factors/validate.py
  --seeds pool      пул альфа-факторов под src/seed_pools (по умолчанию alpha_448)
  --fitness-book B  книга, с которой фитнес берёт числа: b1 (по умолчанию,
                    long-only top-k/drop-n) или b2 (бета-нейтральная, Э-4). Меняет только
                    f1_net_pnl и f5_martin; f2/f3/f4 книжной величины не содержат
  --dags N          max_concurrent_dags (по умолчанию 12, как в exp_22)
  --contour C       контур данных и тайминга: daily (по умолчанию, дневная панель,
                    исполнение по клоузу t+1) или intraday_hour (часовая панель
                    data/panel_hourly, сигнал по клоузу часа h, исполнение по опену
                    часа h+1, результат по опену h+2; комиссия та же, 3 б.п. за
                    сторону; книга B2 переключается на top_k=3/n_drop=2).
                    intraday_hour выставляет: ALPHA_PANEL_DIR=data/panel_hourly,
                    ALPHA_EVAL_RESAMPLE=1h, ALPHA_EVAL_LAG=decide_t_trade_t1_open,
                    ALPHA_ANNUAL_BARS=2458, ALPHA_B2_TOPK=3, ALPHA_B2_NDROP=2
  --log-level L     DEBUG, INFO, WARNING или ERROR (по умолчанию INFO)
  --metrics-interval N  период трёх сборщиков телеметрии, секунды (по умолчанию 120)
  --redis-port N    служебный: порт уже выбран и забронирован внешним вызовом, взять
                    именно его. Руками задавать не нужно, лончер проставляет сам
  --open-holdout    вскрыть выборку 2025+ (один раз на номер эксперимента)
  --resume          продолжить прогон: тот же redis и тот же номер эксперимента
  --dry-run         напечатать план и выйти, ничего не запуская
EOF
}

NAME=""; MODEL=""; EPOCHS=""; CANDIDATES=""; PARALLEL=""; DAGS=""; FIT=""
LOG_LEVEL=INFO; METRICS_INTERVAL=120
# Дефолты повторяют эталонный прогон exp_22 (experiments/exp_22/run_meta.json):
# f2_ic на книге b1, 100 эпох, 40 кандидатов за эпоху, 25 мутаций в работе, 12 DAG.
# Дефолт портфеля бэктеста k=3/n_drop=2 живёт в scripts/backtest.py и сюда НЕ переносится:
# ALPHA_TK_TOPK/ALPHA_TK_NDROP в окружении эволюции меняют карту метрик и гейт is_valid
# каждого кандидата (validate.py, вызов simulate_topk_dropout) и ломают сопоставимость
# с exp_22, чей фитнес считался на книге k=10/n_drop=1.
DEF_MODEL="google/gemini-3.1-flash-lite"
DEF_EPOCHS=100
DEF_CANDIDATES=40
DEF_PARALLEL=25
DEF_FIT="ic"        # псевдоним f2_ic (см. _FITNESS_ALIASES в validate.py)
DEF_DAGS=12         # 56 ядер дают nproc/4=14; вся серия Э-3 считалась на 12
# Часовой контур: 24. Оценка одного кандидата на часовой панели идёт 46 с против 1.7 с на
# дневной (замер 2026-09-03, scripts/measure_hourly_contour.py), то есть узкое место это
# CPU, а не память: часовая панель занимает 250 МБ на процесс при 551 ГБ на машине.
# Замер пропускной способности exp_30 при 12 графах: 310 завершённых DAG в час, ровно
# (314/310/349/292/327 по часам), то есть 2.3 минуты слота на кандидата, из них счёта около
# минуты — остальное латентность LLM и накладные расходы стадий. Слоты загружены примерно
# на 40%, поэтому 24 графа упираются не в ядра (нужно около десяти из 56), а в потолок
# одновременных мутаций --parallel.
# 16, а не 24: пул исполнителей движка жёстко ограничен _MAX_POOL_WORKERS=32, и при 32
# графах каждый получает по одному воркеру, а его стадии стоят в общей очереди. При 16
# графах на графа приходится по два воркера, очередь вдвое короче, и граф доходит до конца
# вместо того, чтобы умереть по таймауту. Меньше графов, которые досчитываются, лучше, чем
# вдвое больше, половина из которых выбрасывается.
DEF_DAGS_HOURLY=16
SEEDS=""            # пусто = дефолт контура (см. блок контура ниже); --seeds перекрывает
DEF_SEEDS="alpha_448"          # дневной контур: пул с дневными окнами
DEF_SEEDS_HOURLY="alpha_448_hourly"   # часовой: те же формулы, окна умножены на 10
FITBOOK="b1"        # книга фитнеса: b1 (Э-3) или b2 (Э-4, только f1 и f5)
CONTOUR="daily"     # daily или intraday_hour (часовая панель, тайминг по опенам)
OPEN_HOLDOUT=0; RESUME=0; DRY=0; PORT_ARG=""
while [ $# -gt 0 ]; do
  case "$1" in
    --name)         NAME="${2:-}"; shift 2 ;;
    --model)        MODEL="${2:-}"; shift 2 ;;
    --epochs)       EPOCHS="${2:-}"; shift 2 ;;
    --candidates)   CANDIDATES="${2:-}"; shift 2 ;;
    --parallel)     PARALLEL="${2:-}"; shift 2 ;;
    --dags)         DAGS="${2:-}"; shift 2 ;;
    --log-level)    LOG_LEVEL="${2:-}"; shift 2 ;;
    --metrics-interval) METRICS_INTERVAL="${2:-}"; shift 2 ;;
    --fitness)      FIT="${2:-}"; shift 2 ;;
    --seeds)        SEEDS="${2:-}"; shift 2 ;;
    --fitness-book) FITBOOK="${2:-}"; shift 2 ;;
    --contour)      CONTOUR="${2:-}"; shift 2 ;;
    # Служебный ключ: внешний вызов уже выбрал и ЗАБРОНИРОВАЛ порт, внутренний обязан взять
    # тот же самый. Без него порт выбирался дважды, и два прогона, запущенные подряд, могли
    # выбрать один и тот же (см. блок бронирования ниже).
    --redis-port)   PORT_ARG="${2:-}"; shift 2 ;;
    # Ключи walk-forward отключены 2026-07-28 по итогам замера (см. блок ниже и раздел
    # Окна walk-forward в README). Оставлены с явной ошибкой, чтобы старые команды из
    # логов не запускались молча с другим смыслом.
    # --walkforward)  WF=1; shift ;;
    # --wf-lookback)  WF_LOOKBACK="${2:-}"; shift 2 ;;
    # --wf-test)      WF_TEST="${2:-}"; shift 2 ;;
    --walkforward|--wf-lookback|--wf-test)
      die "ключ $1 отключён: геометрия walk-forward зафиксирована на 100/30/30 (README, раздел Окна walk-forward); гейт по тест-окнам удалён из кода совсем 2026-08-13" ;;
    --open-holdout) OPEN_HOLDOUT=1; shift ;;
    --resume)       RESUME=1; shift ;;
    --dry-run)      DRY=1; shift ;;
    -h|--help)      usage; exit 0 ;;
    *) echo "неизвестный ключ: $1" >&2; usage >&2; exit 2 ;;
  esac
done

is_pos_int(){ case "${1:-}" in ''|*[!0-9]*) return 1 ;; *) [ "$1" -ge 1 ] ;; esac; }
is_exp_name(){ # exp20 или 20
  local n="${1:-}"; n="${n#exp}"
  case "$n" in ''|*[!0-9]*) return 1 ;; *) return 0 ;; esac
}

[ -x "$PYBIN" ] || die "нет интерпретатора $PYBIN"

pools_list(){ # имена пулов альфа-факторов через пробел
  local d out=""
  for d in src/seed_pools/*/; do
    d="${d%/}"; d="${d##*/}"
    case "$d" in __*|.*) continue ;; esac
    out="$out$d "
  done
  printf '%s' "$out"
}

# Набор фитнесов и псевдонимы читаются из validate.py, чтобы лончер и сборка контракта
# не могли разойтись: источник правды у них один. Первая строка вывода — канонические
# имена, вторая — пары alias:canonical.
FITINFO=$("$PYBIN" - src/alpha_factors/validate.py <<'PY'
import ast, pathlib, re, sys
src = pathlib.Path(sys.argv[1]).read_text()
m = re.search(r"(?ms)^_VALID_FITNESS\s*=\s*(\{.*?\})", src)
if not m:
    sys.exit("validate.py: _VALID_FITNESS anchor missing")
print(" ".join(sorted(ast.literal_eval(m.group(1)))))
a = re.search(r"(?ms)^_FITNESS_ALIASES\s*=\s*(\{.*?\})", src)
aliases = ast.literal_eval(a.group(1)) if a else {}
print(" ".join(f"{k}:{v}" for k, v in sorted(aliases.items())))
PY
) || die "не смог прочитать _VALID_FITNESS из src/alpha_factors/validate.py"
FITSET=$(printf '%s\n' "$FITINFO" | sed -n 1p)
FITALIASES=$(printf '%s\n' "$FITINFO" | sed -n 2p)
canon_fit(){ # псевдоним -> каноническое имя; неизвестное значение проходит как есть
  local f p; f=$(printf '%s' "${1:-}" | tr 'A-Z' 'a-z')
  for p in $FITALIASES; do
    case "$p" in "$f":*) printf '%s' "${p#*:}"; return ;; esac
  done
  printf '%s' "$f"
}
in_fitset(){ case " $FITSET " in *" $(canon_fit "${1:-}") "*) return 0 ;; *) return 1 ;; esac; }

# --- недостающие параметры: диалог -------------------------------------------------
# Диалог и ключи командной строки дают один и тот же набор значений, дальше по скрипту
# разницы нет. Диалог включается, если скрипт запущен в терминале и хотя бы один из шести
# обязательных параметров не задан ключом; пул альфа-факторов спрашивается в том же диалоге,
# заданное ключом значение подставляется как значение по умолчанию.
next_exp_id(){ # следующий номер после максимального занятого
  local d n best=0
  for d in experiments/exp_*/; do
    [ -d "$d" ] || continue
    n="${d%/}"; n="${n##*/exp_}"
    case "$n" in ''|*[!0-9]*) continue ;; esac
    n=$((10#$n)); [ "$n" -gt "$best" ] && best="$n"
  done
  echo $((best + 1))
}
ask(){ # $1=вопрос $2=значение по умолчанию; ответ уходит в stdout
  local q="$1" def="${2:-}" reply=""
  if [ -n "$def" ]; then printf '%s [%s]: ' "$q" "$def" > /dev/tty
  else printf '%s: ' "$q" > /dev/tty; fi
  IFS= read -r reply < /dev/tty || reply=""
  [ -n "$reply" ] || reply="$def"
  printf '%s' "$reply"
}

# Дефолты, зависящие от контура, разрешаются ДО диалога: в диалоге они предлагаются как
# значение в скобках, и часовой прогон не должен предлагать дневной пул.
if [ -z "$SEEDS" ]; then
  case "$CONTOUR" in
    intraday_hour) SEEDS="$DEF_SEEDS_HOURLY" ;;
    *)             SEEDS="$DEF_SEEDS" ;;
  esac
fi
# Число одновременных DAG тоже зависит от контура: см. блок контура ниже, там же замер.
if [ -z "$DAGS" ] && [ "$CONTOUR" = intraday_hour ]; then
  DAGS="$DEF_DAGS_HOURLY"
fi

NEED_ASK=0
for v in "$NAME" "$MODEL" "$EPOCHS" "$CANDIDATES" "$PARALLEL" "$FIT"; do
  [ -n "$v" ] || NEED_ASK=1
done
ASKED=0
if [ "$NEED_ASK" = 1 ] && [ -t 0 ] && [ -c /dev/tty ]; then
  ASKED=1
  echo "Параметры прогона. Enter принимает значение в скобках."
  while [ -z "$NAME" ]; do
    NAME=$(ask "Номер прогона (каталог experiments/exp_N)" "$(next_exp_id)")
    if ! is_exp_name "$NAME"; then
      echo "нужно число или expN, получено '$NAME'"; NAME=""; continue
    fi
    # Занятый номер отклонит preflight, но уже после всех вопросов, поэтому проверяем тут.
    if [ "$RESUME" != 1 ] && [ -e "experiments/exp_$((10#${NAME#exp}))" ]; then
      echo "experiments/exp_$((10#${NAME#exp})) уже существует, номер переиспользовать нельзя"
      NAME=""
    fi
  done
  while [ -z "$MODEL" ]; do
    MODEL=$(ask "Модель OpenRouter" "$DEF_MODEL")
  done
  while ! is_pos_int "$EPOCHS"; do
    EPOCHS=$(ask "Эпох (поколений)" "$DEF_EPOCHS")
    is_pos_int "$EPOCHS" || echo "нужно целое >= 1, получено '$EPOCHS'"
  done
  while ! is_pos_int "$CANDIDATES"; do
    CANDIDATES=$(ask "Кандидатов за эпоху" "$DEF_CANDIDATES")
    is_pos_int "$CANDIDATES" || echo "нужно целое >= 1, получено '$CANDIDATES'"
  done
  while ! is_pos_int "$PARALLEL"; do
    PARALLEL=$(ask "Мутаций одновременно в работе" "$DEF_PARALLEL")
    is_pos_int "$PARALLEL" || echo "нужно целое >= 1, получено '$PARALLEL'"
  done
  while ! in_fitset "$FIT"; do
    echo "Фитнес, допустимые значения: $FITSET (ic = f2_ic)"
    FIT=$(ask "Фитнес" "$DEF_FIT")
    in_fitset "$FIT" || echo "неизвестный фитнес '$FIT'"
  done
  echo "Пулы альфа-факторов: $(pools_list)"
  while :; do
    ans=$(ask "Пул альфа-факторов" "$SEEDS")
    [ -d "src/seed_pools/$ans" ] && { SEEDS="$ans"; break; }
    echo "нет пула src/seed_pools/$ans"
  done
fi

# --- проверка аргументов -----------------------------------------------------------
[ -n "$NAME" ]  || { echo "нужен --name <expN|N>" >&2; usage >&2; exit 2; }
is_exp_name "$NAME" || die "--name '$NAME': имя должно быть вида exp20 или 20, потому что стадии постобработки (build_experiment/run_stage2/run_stage3/plot_growth_selected) принимают --exp <int>"
EXP_ID=$((10#${NAME#exp}))
NAME="exp$EXP_ID"

# Пропущенные ключи берут дефолты exp_22: так неинтерактивный запуск (cron, другой
# скрипт, tmux) обходится одним --name, и его команда совпадает с диалоговой.
[ -n "$MODEL" ]      || MODEL="$DEF_MODEL"
[ -n "$FIT" ]        || FIT="$DEF_FIT"
[ -n "$EPOCHS" ]     || EPOCHS="$DEF_EPOCHS"
[ -n "$CANDIDATES" ] || CANDIDATES="$DEF_CANDIDATES"
[ -n "$PARALLEL" ]   || PARALLEL="$DEF_PARALLEL"
[ -n "$DAGS" ]       || DAGS="$DEF_DAGS"
for pair in "epochs:$EPOCHS" "candidates:$CANDIDATES" "parallel:$PARALLEL" "dags:$DAGS"; do
  key="${pair%%:*}"; val="${pair#*:}"
  is_pos_int "$val" || die "--$key '$val': нужно целое >= 1"
done

[ -d "src/seed_pools/$SEEDS" ] || die "--seeds '$SEEDS': нет пула src/seed_pools/$SEEDS (есть: $(pools_list))"
case "$FITBOOK" in b1|b2) : ;; *) die "--fitness-book '$FITBOOK': допустимы b1 и b2" ;; esac
# Прогон «F2 на B2» был бы побитовой копией «F2 на B1»: эти три формулы считаются по
# рангам и книжной величины не содержат. Отклоняем здесь, а не в сборке контракта, чтобы
# ошибка вылезла в терминале пользователя до создания папки эксперимента.
if [ "$FITBOOK" = b2 ] && [ "${ALPHA_ROBUST_PROTOCOL:-0}" != 1 ]; then
  case "$FIT" in
    f1_net_pnl|f5_martin|net_pnl|pnl|f1|martin|martin_recency|upi|f5) : ;;
    *) die "--fitness-book b2 бессмыслен для --fitness '$FIT': формула считается по рангам и книгу не читает, прогон был бы копией прогона на b1" ;;
  esac
fi
in_fitset "$FIT" || die "--fitness '$FIT': неизвестный фитнес; допустимы: $FITSET"
# Канонизация псевдонима (ic -> f2_ic) до сборки контракта и паспорта: сборка контракта
# принимает только канонические имена, а паспорт прогона должен совпадать с exp_22.
FIT=$(canon_fit "$FIT")

# --- контур intraday_hour -----------------------------------------------------------
# Часовая панель кодирует ret как total-return открытие-к-открытию, поэтому прежняя
# механика симуляторов (score.shift(1), первый заработанный бар t+2) означает на ней
# ровно контурный тайминг: сигнал по закрытию часа h, исполнение по открытию часа h+1
# (с комиссией 3 б.п.), результат по открытию часа h+2 (= закрытию h+1 внутри дня).
# Экспорт стоит до FINAL_ARGS и до записи паспорта: переменные читаются на импорте
# foundation, и их наследуют и эволюция, и постобработка внутри tmux-сессии.
#
# Таймаут DAG зависит от контура. 600 с подобраны под дневную панель (~200 тыс. строк).
# На часовой панели (~2.1 млн строк, контекст ~219 МБ на стадию) оценка одного кандидата
# в разы дольше, и при 12 одновременных DAG очередь к пулу воркеров входит в тот же
# таймаут: замер exp30 2026-08-13 дал 66 из 122 DAG убитыми по таймауту 600 с, причём
# таймаутнутая программа помечается DISCARDED без повтора (dag_runner._maintain).
DAG_TIMEOUT=600
case "$CONTOUR" in
  daily) : ;;
  intraday_hour)
    export ALPHA_PANEL_DIR="${ALPHA_PANEL_DIR:-data/panel_hourly}"
    export ALPHA_EVAL_RESAMPLE="1h"
    export ALPHA_EVAL_LAG="decide_t_trade_t1_open"
    # --- горизонт удержания и каденция книги (2026-09-03) --------------------------
    # Одна величина в двух местах, и разводить их нельзя: цель предсказания это
    # накопленная остаточная доходность 10 баров (торговый день основной сессии), и книга
    # держит состав ровно эти 10 баров. Прогон exp_30 шёл с единицей в обоих местах, то
    # есть отбирал факторы по способности угадать СЛЕДУЮЩИЙ ЧАС и переставлял книгу
    # каждый час. Замер на 32 семенах (scripts/measure_hourly_contour.py, медианы):
    #
    #   режим                     оборот сигнала  оборот B2  pnl B2    Sharpe B1
    #   exp_30 (1/1)                        1458       2550   -99.8%        0.19
    #   контур сейчас (10/10)                151        262   -43.5%        0.60
    #   дневной контур для сверки            121         72   -12.3%        0.64
    #
    # То есть комиссия перестала съедать книгу: оборот упал в десять раз и вернулся в ту
    # шкалу, в которой калибровался штраф за оборот (П-16).
    export ALPHA_EVAL_HORIZON_BARS="${ALPHA_EVAL_HORIZON_BARS:-10}"
    export ALPHA_TK_REBALANCE="${ALPHA_TK_REBALANCE:-10}"
    # Узлы ниш MAP-Elites, посчитанные НА ЧАСОВОЙ панели по часовому пулу. Дневные узлы
    # (src/foundation/behavior_knots.json) на часовой сетке вырождаются: ic_decay_horizon
    # у четверти архива exp_30 упирался в пол 1 бар, и все они попадали в одну клетку,
    # отчего покрытие печаталось как 178 клеток из 148 достижимых.
    export ALPHA_BEHAVIOR_KNOTS="${ALPHA_BEHAVIOR_KNOTS:-$PWD/src/foundation/behavior_knots_hourly.json}"
    # Экономический гейт стадии 2 (см. factor_research.pool.factor_gate_report). На
    # часовой панели окно допуска это 29 461 бар, |t_NW| доходит до 23 при среднем RankIC
    # 0.003, и статистическая конъюнкция допускает факторы, у которых после комиссии не
    # остаётся ничего: exp_30 допустил 236 таких, композит дал -44.65% на окне допуска.
    export ALPHA_ECON_GATE="${ALPHA_ECON_GATE:-1}"
    # Потолок длины окна: год часовой сетки. Фактор с окном длиннее года на десятилетнем
    # спане обучения оставляет считанные независимые наблюдения, а по всем признакам
    # устойчивости выглядит образцовым.
    export ALPHA_MAX_WINDOW_BARS="${ALPHA_MAX_WINDOW_BARS:-2458}"
    # Разрез по рыночным режимам: на первом прогоне контура это ДИАГНОСТИКА (0), не гейт.
    # Порог допуска по режимам объявляется до прогона и меняет состав библиотеки, поэтому
    # включать его вслепую, не увидев ни одного разреза, значило бы гадать: сначала числа
    # по режимам в stage2_report, потом решение о пороге.
    export ALPHA_REGIME_GATE="${ALPHA_REGIME_GATE:-0}"
    # среднее число часовых баров основной сессии в год на FIT-спане 2014-2022
    # (печатает scripts/build_panel_hourly.py)
    export ALPHA_ANNUAL_BARS="${ALPHA_ANNUAL_BARS:-2458}"
    # книга B2 контура: рыночно-нейтральный портфель top_k=3 / n_drop=2
    export ALPHA_B2_TOPK="${ALPHA_B2_TOPK:-3}"
    export ALPHA_B2_NDROP="${ALPHA_B2_NDROP:-2}"
    # часовая панель в pickle ~219 МБ, дефолтный потолок вывода стадии 64 МБ её режет
    export GIGAEVO_MAX_OUTPUT_SIZE="${GIGAEVO_MAX_OUTPUT_SIZE:-536870912}"
    # 7200 с. Замер прогона 2026-09-04 (448 семян часового пула, 32 графа): тяжёлая
    # стадия идёт p50=107 с, p90=140 с, max=211 с — равномерно, без выбросов. Кандидат
    # проходит три такие стадии (фактор, префиксный повтор, валидатор), и при 32 графах на
    # пул из 32 воркеров они встают в очередь друг за другом, из-за чего граф не
    # укладывался в 2400 с: 193 программы из 448 вылетели по таймауту, а таймаутнутая
    # помечается DISCARDED без повтора, то есть работа выбрасывается.
    # ПОЧЕМУ ДОРОЖЕ ПРЕЖНЕГО ЗАМЕРА: 46 с измерялись на семенах с ДНЕВНЫМИ окнами; после
    # растяжки окон x10 (пул alpha_448_hourly) скользящие операции стали вдвое-втрое
    # тяжелее. Растяжка при этом себя оправдывает — валидность семян 75% против 50%,
    # лучший фитнес 3.03 против 1.03 у exp_30, — но её цену надо было пересчитать.
    DAG_TIMEOUT=7200
    PANEL_DIR="$ALPHA_PANEL_DIR"
    [ -f "$PANEL_DIR/train.parquet" ] || die "контур intraday_hour: нет $PANEL_DIR/train.parquet (соберите: $PYBIN scripts/build_panel_hourly.py)"
    [ -f "$ALPHA_BEHAVIOR_KNOTS" ] || die "контур intraday_hour: нет узлов ниш $ALPHA_BEHAVIOR_KNOTS (соберите: PYTHONPATH=src $PYBIN scripts/build_behavior_knots.py --pool $SEEDS --jobs 28)"
    ;;
  *) die "--contour '$CONTOUR': допустимы daily и intraday_hour" ;;
esac

# Настраиваемая геометрия walk-forward отключена 2026-07-28. Замеры на архиве exp_20
# (13 факторов, полный период с 2014 года, scratchpad/audit_wf_geometry.py):
#   1. смена геометрии со 100/30/30 на 250/60/60 почти не меняет порядок кандидатов
#      (Spearman по calmar +0.918, по net_pnl +0.824, по pnl_ulcer +0.813, совпадение
#      топ-4 три из четырёх), но поднимает уровень метрик (средний calmar +0.790 -> +0.904),
#      то есть прогоны с разной геометрией становятся несопоставимы, а отбирается то же;
#   2. в окне 30 дней подбирается только размер книги top_k из трёх значений, сам фактор
#      свободных параметров не имеет (TUNE_GRID в src/foundation/tz_walkforward.py);
#   3. гейт устойчивости по тест-окнам на отборе 2022-2023 определяется одним окном
#      2022-01-03..2022-03-29: у всех 194 кандидатов exp_20 самая глубокая просадка именно
#      там, доля прошедших порог worst_block_mdd идёт 0% при 0.30, 2% при 0.35 (значение по
#      умолчанию) и 100% при 0.55, оба условия вместе проходит 1 кандидат из 194.
# Геометрия зафиксирована значениями по умолчанию tz_walkforward (100/30/30). Сам гейт по
# тест-окнам удалён из кода совсем 2026-08-13.
# if [ "$WF" = 1 ]; then
#   [ -n "$WF_LOOKBACK" ] || WF_LOOKBACK=100
#   [ -n "$WF_TEST" ] || WF_TEST=30
#   is_pos_int "$WF_LOOKBACK" || die "--wf-lookback '$WF_LOOKBACK': нужно целое >= 1"
#   is_pos_int "$WF_TEST" || die "--wf-test '$WF_TEST': нужно целое >= 1"
#   [ "$WF_LOOKBACK" -gt 30 ] || die "ALPHA_WF_LOOKBACK=$WF_LOOKBACK: lookback должен быть строго больше 30 (VAL_LEN=30 в src/foundation/tz_walkforward.py:29, MINI_TRAIN = lookback - 30)"
#   export ALPHA_WF_LOOKBACK="$WF_LOOKBACK"
#   export ALPHA_WF_TEST="$WF_TEST"
#   export ALPHA_WF_STEP="$WF_TEST"
# fi

# Полный набор ключей прогона после диалога и подстановки значений по умолчанию. Именно
# он уходит во вложенный запуск внутри tmux, поэтому там ничего спрашивать не нужно, а в
# логе запуска остаётся строка, которую можно повторить руками.
case "$LOG_LEVEL" in DEBUG|INFO|WARNING|ERROR) : ;; *) die "--log-level: DEBUG, INFO, WARNING или ERROR" ;; esac
case "$METRICS_INTERVAL" in ''|*[!0-9]*|0) die "--metrics-interval: положительное целое" ;; esac
export ALPHA_LOG_LEVEL="$LOG_LEVEL" ALPHA_METRICS_INTERVAL="$METRICS_INTERVAL"
FINAL_ARGS=(--log-level "$LOG_LEVEL" --metrics-interval "$METRICS_INTERVAL" --name "$NAME" --model "$MODEL" --epochs "$EPOCHS" --candidates "$CANDIDATES"
            --parallel "$PARALLEL" --fitness "$FIT" --seeds "$SEEDS" --dags "$DAGS"
            --fitness-book "$FITBOOK" --contour "$CONTOUR")
# --redis-port дописывается ниже, после выбора и брони порта: внутренний вызов обязан взять
# тот же порт, иначе выбор пошёл бы заново и мог совпасть с портом соседнего прогона.
# [ "$WF" = 1 ] && FINAL_ARGS+=(--walkforward --wf-lookback "$WF_LOOKBACK" --wf-test "$WF_TEST")
[ "$OPEN_HOLDOUT" = 1 ] && FINAL_ARGS+=(--open-holdout)
[ "$RESUME" = 1 ] && FINAL_ARGS+=(--resume)

if [ "$ASKED" = 1 ] && [ "$DRY" != 1 ]; then
  echo
  echo "Команда прогона: scripts/run_alpha.sh ${FINAL_ARGS[*]}"
  case "$(ask "Запускать" y)" in
    y|Y|yes|да|д) : ;;
    *) echo "запуск отменён"; exit 1 ;;
  esac
fi

CONTRACT="$B/src/alpha_factors_run/$NAME"
RUNTIME="$B/.redis_runtime_$NAME"
RUN_LOG="experiments/logs/${NAME}_run.log"
EXP_DIR="experiments/exp_$EXP_ID"
if [ "${ALPHA_LOCAL_CONTEXT:-0}" = 1 ]; then
  export ALPHA_LLM_COST_LEDGER="$B/reports/parallel/${NAME}_llm_usage.jsonl"
  export ALPHA_LLM_COST_SUMMARY="$B/reports/parallel/${NAME}_cost.json"
fi

preflight(){
  [ -f .env ] || die ".env нет (OPENAI_API_KEY для OpenRouter)"
  [ -x "$RS" ] || die "redis-server нет: $RS"
  [ -x "$PYBIN" ] || die "нет интерпретатора $PYBIN"
  # Константы П-16 обязаны совпадать с зарегистрированными в протоколе. Расхождение уже
  # случалось: калибровка переписала docs/protocol/p16_calibration.json, а константа в
  # validate.py осталась прежней, и прогон ушёл бы с одним штрафом за оборот, тогда как
  # протокол описывал бы другой. Проверка стоит до первой мутации, а не в тестах, потому
  # что калибровка идёт своим темпом и файл меняется между прогоном тестов и запуском.
  PYTHONPATH=src ALPHA_CONTOUR="$CONTOUR" "$PYBIN" - <<'PY' || die "константы П-16 разошлись с протоколом"
import json, os, sys
from pathlib import Path
import alpha_factors.validate as v
p = Path("docs/protocol/p16_calibration.json")
if not p.exists():
    print(f"FATAL: {p} нет: калибровка П-16 не записана", file=sys.stderr); sys.exit(1)
doc = json.loads(p.read_text())
# Регистрация ведётся ПО КОНТУРАМ (2026-09-03): величина, откалиброванная на дневных
# барах, обязана быть отдельно подтверждена на часовых, даже когда совпадает с дневной.
# Отсутствие блока контура это провал проверки, а не повод взять дневное значение.
contour = os.environ.get("ALPHA_CONTOUR", "daily")
by_contour = doc.get("registered_by_contour") or {}
if by_contour:
    if contour not in by_contour:
        print(f"FATAL: контур {contour!r} не зарегистрирован в {p} "
              f"(есть: {sorted(by_contour)})", file=sys.stderr)
        sys.exit(1)
    reg = by_contour[contour]
else:
    reg = doc.get("registered") or {}
pairs = [("ALPHA_TURNOVER_PENALTY", v.TURNOVER_PENALTY), ("ALPHA_MARTIN_LAMBDA_D", v.MARTIN_LAMBDA_D)]
bad = []
for k, got in pairs:
    if k not in reg:
        bad.append((k, "нет в протоколе", got)); continue
    if abs(float(reg[k]) - float(got)) > 1e-12:
        bad.append((k, reg[k], got))
for k, want, got in bad:
    print(f"FATAL: {k}: протокол {want!r}, прогон {got!r}", file=sys.stderr)
sys.exit(1 if bad else 0)
PY
  log "П-16: штраф за оборот и коэффициент разброса совпадают с протоколом"
  if [ "$RESUME" != 1 ] && [ -e "$EXP_DIR" ]; then
    die "$EXP_DIR уже существует: номер эксперимента переиспользовать нельзя (замок холдаута experiments/exp_$EXP_ID/test/UNLOCKED_ONCE.flag и архив привязаны к номеру). Возьмите свободный --name или добавьте --resume"
  fi
  mkdir -p experiments/logs
}

# --- сухой прогон ------------------------------------------------------------------
if [ "$DRY" = 1 ]; then
  echo "[dry-run] name=$NAME exp_id=$EXP_ID fitness=$FIT book=$FITBOOK seeds=$SEEDS model=$MODEL contour=$CONTOUR panel=$PANEL_DIR"
  echo "[dry-run] epochs=$EPOCHS candidates=$CANDIDATES parallel=$PARALLEL dags=$DAGS resume=$RESUME open_holdout=$OPEN_HOLDOUT"
  if [ "${ALPHA_ROBUST_PROTOCOL:-0}" = 1 ]; then
    echo "[dry-run] robust: 24 frozen evolution quarters, 8 admission quarters, one frozen 2023-2024 test"
  else
    echo "[dry-run] walk-forward: 100/30/30 из tz_walkforward, настройка геометрии отключена"
  fi
  [ -e "$EXP_DIR" ] && [ "$RESUME" != 1 ] && echo "[dry-run] ВНИМАНИЕ: $EXP_DIR уже существует, настоящий запуск будет отклонён"
  [ -f .env ] || echo "[dry-run] ВНИМАНИЕ: .env нет (OPENAI_API_KEY)"
  [ -x "$RS" ] || echo "[dry-run] ВНИМАНИЕ: redis-server нет: $RS"
fi

# --- контракт ----------------------------------------------------------------------
BUILD_CMD=("$PYBIN" scripts/build_run_contract.py --fitness "$FIT" --seeds "$SEEDS"
           --fitness-book "$FITBOOK" --contour "$CONTOUR" --out "$CONTRACT")

# --- свободный порт redis ----------------------------------------------------------
pick_port(){ # печатает первый свободный порт 6400..6499
  "$PYBIN" - "$B" "$RUNTIME" <<'PY'
import pathlib, re, socket, sys
base, mine = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]).name
taken = set()
for conf in base.glob(".redis_runtime_*/redis.conf"):
    if conf.parent.name == mine:
        continue
    m = re.search(r"(?m)^port\s+(\d+)", conf.read_text())
    if m:
        taken.add(int(m.group(1)))
for p in range(6400, 6500):
    if p in taken:
        continue
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", p)) != 0:
            print(p)
            sys.exit(0)
sys.exit("нет свободного порта в диапазоне 6400..6499")
PY
}

write_redis_conf(){ # $1=port; конфиг СРАЗУ занимает порт для конкурирующих лончеров
  mkdir -p "$RUNTIME"
  cat > "$RUNTIME/redis.conf" <<EOF
port $1
bind 127.0.0.1
dir $RUNTIME
dbfilename $NAME.rdb
# Периодические снимки. С save "" архив жил только в памяти: падение узла или kill -9
# уносило прогон целиком, и --resume было нечего поднимать. Файлы .rdb в
# .redis_runtime_exp1* датированы 23 июля, то есть архивы прогонов 24 июля на диск не
# попали ни разу. 300/100 и 60/10000 дают снимок раз в несколько минут под нагрузкой;
# программа после обрезки весит ~0.9 МБ, поэтому форк BGSAVE недорогой.
save 300 100
save 60 10000
rdbcompression yes
rdbchecksum yes
# Иначе первая же неудачная фоновая запись переводит redis в режим отказа от записей и
# роняет прогон. Потеря снимка не повод останавливать эволюцию.
stop-writes-on-bgsave-error no
appendonly no
maxmemory-policy noeviction
daemonize no
timeout 0
tcp-keepalive 60
pidfile $RUNTIME/redis.pid
logfile $RUNTIME/redis.log
EOF
}

# Порт берётся ровно один раз за прогон и бронируется записью redis.conf, потому что
# pick_port считает порт занятым по существующим конфигам и по открытому сокету. Раньше
# выбор шёл дважды, во внешнем вызове и заново внутри tmux, а конфиг писался только внутри,
# уже после сборки контракта: между стартом первого прогона и подъёмом его redis проходили
# десятки секунд, и второй прогон, запущенный в этом окне, выбирал тот же порт. Дальше
# start_redis видел «уже отвечает», проверка пустоты db0 в этот момент проходила, и два
# варианта Э-3 молча делили один архив. Теперь выбор и бронь идут под flock, поэтому даже
# одновременный запуск пяти прогонов сериализуется на этом участке.
if [ -n "$PORT_ARG" ]; then          # внутренний вызов: порт уже забронирован внешним
  is_pos_int "$PORT_ARG" || die "--redis-port '$PORT_ARG': нужно целое >= 1"
  PORT="$PORT_ARG"
elif [ "$RESUME" = 1 ] && [ -f "$RUNTIME/redis.conf" ]; then
  PORT=$(awk '$1=="port"{print $2; exit}' "$RUNTIME/redis.conf")
  [ -n "$PORT" ] || die "$RUNTIME/redis.conf: не нашёл директиву port"
elif [ "$RESUME" = 1 ]; then
  die "--resume: нет $RUNTIME/redis.conf, продолжать нечего"
elif [ "$DRY" = 1 ]; then            # сухой прогон не создаёт ни одного файла
  PORT=$(pick_port) || die "не смог выбрать порт redis"
else
  # Проверки идут ДО брони: иначе отказ preflight (занятый номер эксперимента, разошедшиеся
  # с протоколом константы) оставил бы конфиг, вечно держащий порт занятым для соседей.
  preflight
  LOCK="$B/.redis_port.lock"
  exec 9>"$LOCK" || die "не смог открыть $LOCK"
  flock 9 || die "не смог взять блокировку $LOCK"
  PORT=$(pick_port) || die "не смог выбрать порт redis"
  write_redis_conf "$PORT"
  flock -u 9
  exec 9>&-
  log "redis :$PORT забронирован ($RUNTIME/redis.conf)"
fi
# Внутренний вызов внутри tmux получает готовый порт и заново его не выбирает.
[ -n "$PORT_ARG" ] || FINAL_ARGS+=(--redis-port "$PORT")

# --- argv эволюции -----------------------------------------------------------------
[ "$RESUME" = 1 ] && RESUME_FLAG=true || RESUME_FLAG=false
# --model уходит только переменной окружения: id со слэшем не становится токеном команды.
RUN_ENV=(
  "ALPHA_FITNESS_METRIC=$FIT"
  # Цель предсказания это бета-резидуал по индивидуальной бете (П-3). Прежний режим
  # ALPHA_TARGET_MODE=ruonia_excess вычитал ставку, одинаковую для всех бумаг дня, то есть
  # сдвигал кросс-секцию на константу: к такому сдвигу и Спирмен, и Пирсон инвариантны
  # точно, значит режим был тождествен работе без очистки вообще.
  ALPHA_TARGET_MODE=market
  # Бенчмарк резидуализации выбран экспериментом Э-1 и зафиксирован для всех последующих
  # прогонов: индекс МосБиржи против равновзвешенного среднего дал перенос RankIC 0.304
  # против 0.157 на пуле alpha_448 (docs/protocol/e1_benchmark_choice.json). Значение
  # передаётся явно, чтобы выбор не держался на значении по умолчанию в коде.
  ALPHA_MARKET_PROVIDER=imoex
  ALPHA_BOOK=long
  # Книга, с которой приспособленность берёт числа (Э-4). b1 это Э-3, b2 переводит f1 и
  # f5 на бета-нейтральную книгу; поставляемая книга и таблица метрик не меняются.
  "ALPHA_FITNESS_BOOK=$FITBOOK"
  "ALPHA_LLM_MODEL=$MODEL"
  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
  PYTHONPATH=src:src/gigaevo_core
)
# Контур intraday_hour: переменные уже экспортированы выше, но эволюция получает их и
# явно, чтобы строка запуска в dry-run/логе была самодостаточной.
if [ "$CONTOUR" = intraday_hour ]; then
  RUN_ENV+=(
    "ALPHA_PANEL_DIR=$ALPHA_PANEL_DIR"
    "ALPHA_EVAL_RESAMPLE=$ALPHA_EVAL_RESAMPLE"
    "ALPHA_EVAL_LAG=$ALPHA_EVAL_LAG"
    "ALPHA_ANNUAL_BARS=$ALPHA_ANNUAL_BARS"
    "ALPHA_B2_TOPK=$ALPHA_B2_TOPK"
    "ALPHA_B2_NDROP=$ALPHA_B2_NDROP"
    "GIGAEVO_MAX_OUTPUT_SIZE=$GIGAEVO_MAX_OUTPUT_SIZE"
    "ALPHA_EVAL_HORIZON_BARS=$ALPHA_EVAL_HORIZON_BARS"
    "ALPHA_TK_REBALANCE=$ALPHA_TK_REBALANCE"
    "ALPHA_BEHAVIOR_KNOTS=$ALPHA_BEHAVIOR_KNOTS"
    "ALPHA_ECON_GATE=$ALPHA_ECON_GATE"
    "ALPHA_MAX_WINDOW_BARS=$ALPHA_MAX_WINDOW_BARS"
    "ALPHA_REGIME_GATE=$ALPHA_REGIME_GATE"
  )
fi
RUN_ARGV=(
  "$PYBIN" src/gigaevo_core/run.py
  problem.name=alpha_factors "problem.dir=$CONTRACT" experiment=alpha_factors
  "algorithm=${ALPHA_EVOLUTION_ALGORITHM:-factor_3d_roles_wide}" llm=openrouter
  "max_generations=$EPOCHS" redis.host=127.0.0.1 "redis.port=$PORT" redis.db=0
  "redis.resume=$RESUME_FLAG" redis_connection_pool_timeout=60 "dag_timeout=$DAG_TIMEOUT"
  "experiment_name=alpha_factors_$NAME"
  "max_concurrent_dags=$DAGS" "engine_config.max_in_flight=$PARALLEL"
  "max_mutations_per_generation=$CANDIDATES"
  "logging.level=$LOG_LEVEL"
  "++engine_config.metrics_collection_interval=$METRICS_INTERVAL"
  "++runner_config.metrics_collection_interval=$METRICS_INTERVAL"
  "++redis_storage.config.metrics_interval=$METRICS_INTERVAL"
)
if [ "${ALPHA_ROBUST_PROTOCOL:-0}" = 1 ] && [ "${ALPHA_OBSERVE_EPOCHS:-0}" = 1 ]; then
  RUN_ARGV+=("evolution_engine._target_=alpha_pipeline.observed_engine.ObservedEvolutionEngine")
  export ALPHA_CHECKPOINT_DIR="$B/$EXP_DIR/checkpoints"
fi
if [ "${ALPHA_LOCAL_CONTEXT:-0}" = 1 ]; then
  RUN_ARGV+=("pipeline_builder._target_=alpha_pipeline.parallel_builder.ParallelContextPipelineBuilder"
             "++runner_config.prefetch_factor=1"
             "llm.models.0._target_=alpha_pipeline.llm_cost.AccountedChatOpenAI"
             "+llm.models.0.extra_body.reasoning.effort=low"
             "+llm.models.0.extra_body.provider.max_price.prompt=0.5"
             "+llm.models.0.extra_body.provider.max_price.completion=3.0")
fi
# Набор порогов допуска здесь НЕ передаётся намеренно (П-8): он зафиксирован по умолчанию
# в scripts/postrun_alpha.sh (ensemble) и обязан быть одним и тем же во всех сравниваемых
# прогонах. Другой набор берётся только ручным вызовом постобработки с ключом --gates, и
# тогда его нужно повторить для каждого варианта приспособленности.
POSTRUN_ARGV=(
  bash scripts/postrun_alpha.sh --exp "$EXP_ID" --fitness "$FIT" --fitness-book "$FITBOOK"
  --redis-port "$PORT" --contract-dir "$CONTRACT" --run-log "$RUN_LOG"
  --contour "$CONTOUR"
)
# Гейт устойчивости по тест-окнам удалён из кода совсем 2026-08-13 (до того был снят с
# автозапуска вместе с ключом --walkforward, причины в блоке выше).
[ "$OPEN_HOLDOUT" = 1 ] && POSTRUN_ARGV+=(--open-holdout)

if [ "$DRY" = 1 ]; then
  printf '[dry-run] contract:'; printf ' %q' "${BUILD_CMD[@]}"; printf '\n'
  echo "[dry-run] redis: порт $PORT, runtime $RUNTIME, dbfilename $NAME.rdb"
  printf '[dry-run] evolution:'; printf ' %q' env "${RUN_ENV[@]}" "${RUN_ARGV[@]}"
  printf ' >> %q 2>&1 &\n' "$RUN_LOG"
  printf '[dry-run] postrun:'; printf ' %q' "${POSTRUN_ARGV[@]}"; printf '\n'
  exit 0
fi

# --- перезапуск внутри detached tmux-сессии ----------------------------------------
# Проверка аргументов уже прошла выше, поэтому кривой ключ падает в терминале
# пользователя, а не молча внутри сессии.
if [ -z "${ALPHA_RUN_IN_TMUX:-}" ]; then
  preflight
  TMUX_BIN="$(command -v tmux 2>/dev/null || true)"
  if [ -z "$TMUX_BIN" ] && [ -x "$HOME/miniforge3/bin/tmux" ]; then
    TMUX_BIN="$HOME/miniforge3/bin/tmux"
  fi
  LAUNCH_LOG="experiments/logs/${NAME}_launch.log"
  INNER="cd $(printf '%q' "$B") && ALPHA_RUN_IN_TMUX=1 bash scripts/run_alpha.sh"
  if [ "${ALPHA_OBSERVE_EPOCHS:-0}" = 1 ]; then
    INNER="cd $(printf '%q' "$B") && source scripts/robust_proxy_env.sh && ALPHA_RUN_IN_TMUX=1 bash scripts/run_alpha.sh"
  fi
  if [ "${ALPHA_LOCAL_CONTEXT:-0}" = 1 ]; then
    INNER="cd $(printf '%q' "$B") && source scripts/parallel_env.sh && ALPHA_RUN_IN_TMUX=1 taskset -c $(printf '%q' "${ALPHA_CPU_LIST:?Set ALPHA_CPU_LIST via scripts/run_parallel.sh}") bash scripts/run_alpha.sh"
  fi
  INNER="$INNER $(printf '%q ' "${FINAL_ARGS[@]}")2>&1 | tee $(printf '%q' "$LAUNCH_LOG")"
  if [ -z "$TMUX_BIN" ]; then
    die "tmux не найден ни в PATH, ни в $HOME/miniforge3/bin/tmux. Поставьте tmux и запустите: tmux new-session -d -s alpha_$NAME '$INNER'"
  fi
  "$TMUX_BIN" new-session -d -s "alpha_$NAME" "$INNER" || die "tmux new-session не удался"
  log "сессия alpha_$NAME запущена"
  log "лог:      $LAUNCH_LOG"
  log "смотреть: tail -f $LAUNCH_LOG"
  log "войти:    tmux attach -t alpha_$NAME"
  exit 0
fi

# --- тело прогона (внутри сессии) --------------------------------------------------
preflight
log "===== $NAME: fitness=$FIT на книге $FITBOOK, seeds=$SEEDS, model=$MODEL, epochs=$EPOCHS, candidates=$CANDIDATES, parallel=$PARALLEL, dags=$DAGS ====="

# Продолжение прогона пересобирает контракт, поэтому сверяем его с тем, под которым
# считался архив.
# Иначе --resume с другим --fitness или --seeds молча подменил бы задачу под уже
# посчитанными метриками, и половина архива оказалась бы оценена по одной цели, половина
# по другой.
# Коэффициент Ulcer из сверки убран вместе с самим членом (П-1): переменная $LAMBDA в
# лончере не задавалась вовсе, и при set -u продолжение прогона падало здесь с
# «LAMBDA: unbound variable» (rc=127), то есть --resume не работал ни разу с момента
# перехода на пять формул. Сверяются те два ключа, которые контракт действительно несёт.
if [ "$RESUME" = 1 ] && [ -f "$CONTRACT/BUILD_INFO.json" ]; then
  "$PYBIN" - "$CONTRACT/BUILD_INFO.json" "$FIT" "$SEEDS" "$FITBOOK" "$CONTOUR" <<'PY' || die "контракт продолжения не совпадает с прошлым"
import json, sys
info = json.load(open(sys.argv[1]))
want = {"fitness": sys.argv[2], "pool": sys.argv[3], "fitness_book": sys.argv[4]}
# контуры до 2026-08-13 контракт не записывал: отсутствие ключа читается как daily
want["contour"] = sys.argv[5]
info.setdefault("contour", "daily")
bad = [(k, info.get(k), v) for k, v in want.items() if str(info.get(k)) != v]
for key, was, now in bad:
    print(f"FATAL: --resume меняет {key}: архив считался при {was!r}, запрошено {now!r}",
          file=sys.stderr)
sys.exit(1 if bad else 0)
PY
  log "продолжение: контракт совпадает с прошлым (fitness=$FIT на книге $FITBOOK, seeds=$SEEDS)"
fi

log "контракт: $CONTRACT"
"${BUILD_CMD[@]}" || die "сборка контракта не удалась"

# Папка эксперимента заводится СРАЗУ, до первой мутации, и в ней лежит паспорт прогона.
# Раньше experiments/exp_N появлялась только на постобработке, то есть по ходу прогона
# не было ни одного места, где видно, чем этот номер занят и с какими параметрами
# считается. Паспорт пишется до запуска, значит его нельзя подогнать под результат.
mkdir -p "$EXP_DIR"
PYTHONPATH=src "$PYBIN" - "$EXP_DIR/run_meta.json" <<PY || die "не смог записать паспорт прогона"
import json, os, sys, time, pathlib
sys.path.insert(0, "scripts")
from panel_fingerprint import run_stamp
import alpha_factors.validate as v
import foundation.universe as u

root = pathlib.Path(".").resolve()
stamp = run_stamp(root, "$PANEL_DIR")
meta = {
    "name": "$NAME", "exp_id": $EXP_ID, "fitness": "$FIT", "fitness_book": "$FITBOOK",
    "contour": "$CONTOUR", "panel_dir": "$PANEL_DIR",
    "seed_pool": "$SEEDS",
    "model": "$MODEL", "epochs": $EPOCHS, "candidates_per_generation": $CANDIDATES,
    "max_in_flight": $PARALLEL, "max_concurrent_dags": $DAGS,
    "log_level": "$LOG_LEVEL", "metrics_interval_seconds": $METRICS_INTERVAL,
    "local_worker_context": os.environ.get("ALPHA_LOCAL_CONTEXT") == "1",
    "executor_workers": int(os.environ.get("ALPHA_EXECUTOR_WORKERS", "32")),
    "cpu_affinity": sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None,
    "factor_timeout_seconds": int(os.environ.get("ALPHA_FACTOR_TIMEOUT_SECONDS", "2400")),
    "factor_memory_mb": int(os.environ.get("ALPHA_FACTOR_MEMORY_MB", "32768")),
    "cost_ledger": os.environ.get("ALPHA_LLM_COST_LEDGER"),
    "cost_summary": os.environ.get("ALPHA_LLM_COST_SUMMARY"),
    "reasoning_effort": "low" if os.environ.get("ALPHA_LOCAL_CONTEXT") == "1" else None,
    "performance_draft": os.environ.get("ALPHA_DRAFT_ONLY") == "1",
    "experiment_random_seed": os.environ.get("ALPHA_EXPERIMENT_RANDOM_SEED"),
    "mechanism_ledger": os.environ.get("ALPHA_MECHANISM_LEDGER"),
    "checkpoint_every_epochs": 5 if os.environ.get("ALPHA_OBSERVE_EPOCHS")=="1" else None,
    "redis_port": $PORT, "redis_runtime": "$RUNTIME", "contract_dir": "$CONTRACT",
    "algorithm": os.environ.get("ALPHA_EVOLUTION_ALGORITHM", "factor_3d_roles_wide"), "pipeline": "with_context_prefix",
    "market_provider": "imoex", "target_mode": "market", "book": "long",
    "resume": bool($RESUME), "open_holdout": bool($OPEN_HOLDOUT),
    "started_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    "run_log": "$RUN_LOG",
    # Привязка прогона к состоянию данных и кода. Панель лежит вне git, поэтому без
    # отпечатка её файлов номер эксперимента задним числом не связать с тем срезом, на
    # котором считался архив.
    "repo": stamp["repo"],
    "panel": stamp["panel"],
    # Вселенная и капитал книги входят в приспособленность через потолок веса по обороту
    # (П-23, пункт 2): недоразмещённое остаётся деньгами без ставки, поэтому величина
    # капитала двигает F1 и F5. Без записи в паспорт прогон задним числом не связать с той
    # вселенной, на которой считался архив.
    "constants": {"ALPHA_TURNOVER_PENALTY": v.TURNOVER_PENALTY,
                  "ALPHA_MARTIN_LAMBDA_D": v.MARTIN_LAMBDA_D,
                  # Горизонт удержания, каденция книги, узлы ниш и экономический гейт:
                  # они меняют И приспособленность, И допуск, поэтому прогон обязан
                  # записать их в паспорт наравне с константами П-16.
                  "ALPHA_EVAL_HORIZON_BARS": os.environ.get("ALPHA_EVAL_HORIZON_BARS", "1"),
                  "ALPHA_TK_REBALANCE": os.environ.get("ALPHA_TK_REBALANCE", "1"),
                  "ALPHA_BEHAVIOR_KNOTS": os.environ.get("ALPHA_BEHAVIOR_KNOTS", ""),
                  "ALPHA_ECON_GATE": os.environ.get("ALPHA_ECON_GATE", ""),
                  "ALPHA_MAX_WINDOW_BARS": os.environ.get("ALPHA_MAX_WINDOW_BARS", ""),
                  "ALPHA_REGIME_GATE": os.environ.get("ALPHA_REGIME_GATE", ""),
                  "ALPHA_ANNUAL_BARS": os.environ.get("ALPHA_ANNUAL_BARS", "252"),
                  "ALPHA_BOOK_CAPITAL": u.BOOK_CAPITAL_RUB,
                  "ALPHA_ADV_PARTICIPATION": u.PARTICIPATION,
                  "ALPHA_MAX_WEIGHT": u.MAX_WEIGHT,
                  "ALPHA_UNIVERSE_MAX_NAMES": u.MAX_NAMES,
                  "ALPHA_UNIVERSE_MIN_ADV": u.MIN_ADV_RUB,
                  "ALPHA_UNIVERSE_ADV_WINDOW": u.ADV_WINDOW,
                  "ALPHA_UNIVERSE_MIN_HISTORY": u.MIN_HISTORY_BARS,
                  "ALPHA_UNIVERSE_MIN_TRADED": u.MIN_TRADED_FRAC,
                  "ALPHA_TK_TOPK": v.TK_TOPK, "ALPHA_TK_NDROP": v.TK_NDROP,
                  "ALPHA_TK_FEE": v.TK_FEE,
                  # контур: часовой выставляет 2458/3/2, дневной живёт на дефолтах
                  "ALPHA_ANNUAL_BARS": float(os.environ.get("ALPHA_ANNUAL_BARS", "252")),
                  "ALPHA_B2_TOPK": int(os.environ.get("ALPHA_B2_TOPK", "10")),
                  "ALPHA_B2_NDROP": int(os.environ.get("ALPHA_B2_NDROP", "1")),
                  "eval_protocol": v.EVAL_PROTOCOL.fingerprint()},
}
if os.environ.get("ALPHA_ROBUST_PROTOCOL") == "1":
    from foundation.development_protocol import load_manifest
    meta["robust_protocol"] = load_manifest()
p = pathlib.Path(sys.argv[1])
if p.exists():           # продолжение прогона дописывает историю, а не затирает её
    old = json.loads(p.read_text())
    meta["previous"] = old.get("previous", []) + [{k: old.get(k) for k in
                        ("started_at", "epochs", "fitness", "model", "resume",
                         "repo", "panel")}]
p.write_text(json.dumps(meta, indent=2, ensure_ascii=False))
print(f"паспорт прогона: {p}")
print(f"  коммит: {stamp['repo']['commit'][:12] or '(нет git)'} "
      f"ветка {stamp['repo']['branch'] or '-'} "
      f"{'ГРЯЗНОЕ ДЕРЕВО: ' + str(stamp['repo']['dirty_files']) + ' файлов' if stamp['repo']['dirty'] else 'дерево чистое'}")
print(f"  панель: {stamp['panel']['digest'][:12]} ({stamp['panel']['dir']})")
PY
if PYTHONPATH=src "$PYBIN" -c "
import sys; sys.path.insert(0,'scripts')
from panel_fingerprint import repo_state
sys.exit(0 if repo_state('.')['dirty'] else 1)" 2>/dev/null; then
  log "ВНИМАНИЕ: дерево не закоммичено, паспорт прогона привязан к коммиту с пометкой dirty"
fi

start_redis(){ # $1=port $2=runtime_dir
  local P=$1 D=$2
  if "$PYBIN" -c "import redis; redis.Redis(port=$P, socket_connect_timeout=3).ping()" 2>/dev/null; then
    log "redis :$P уже отвечает"; return 0
  fi
  rm -f "$D/redis.pid"
  nohup "$RS" "$D/redis.conf" >> "$D/redis_stdout.log" 2>&1 &
  local i
  for i in $(seq 1 24); do
    sleep 3
    "$PYBIN" -c "import redis; redis.Redis(port=$P, socket_connect_timeout=3).ping()" 2>/dev/null \
      && { log "redis :$P готов"; return 0; }
  done
  log "FATAL: redis :$P не поднялся"; return 1
}

# Конфиг уже написан внешним вызовом под блокировкой (бронь порта), поэтому здесь его
# только проверяем: отсутствие означает, что внутренний вызов запустили руками в обход
# лончера, и тогда порт никем не забронирован.
mkdir -p "$RUNTIME"
[ -f "$RUNTIME/redis.conf" ] || write_redis_conf "$PORT"
CONF_PORT=$(awk '$1=="port"{print $2; exit}' "$RUNTIME/redis.conf")
[ "$CONF_PORT" = "$PORT" ] || die "$RUNTIME/redis.conf: порт $CONF_PORT, а прогон идёт на $PORT"
start_redis "$PORT" "$RUNTIME" || die "redis :$PORT не поднялся"

if [ "$RESUME" != 1 ]; then
  n=$("$PYBIN" -c "import redis;print(redis.Redis(port=$PORT,db=0).dbsize())" 2>/dev/null)
  [ "${n:-1}" = "0" ] || die "redis :$PORT db0 не пуста (dbsize=$n): возьмите другой --name или добавьте --resume"
fi

# Лог прогона дописывается (>>), потому что резюм обязан продолжать один файл: постобработка
# строит по нему графики эволюции и должна видеть все эпохи, а не последний отрезок. Но у
# НОВОГО прогона под тем же именем в файле остаётся чужая история: 2026-07-29 серия 21-27
# была перезапущена после правки, и логи склеились с прерванной, из-за чего и графики, и
# подсчёт эпох читали два прогона как один. Поэтому не-резюм отодвигает старый файл в
# сторону, а не затирает его: разбирать прерванный прогон потом всё равно приходится.
if [ "$RESUME" != 1 ] && [ -s "$RUN_LOG" ]; then
  ARCHIVED="${RUN_LOG%.log}_$(date '+%m%d_%H%M%S').log"
  mv "$RUN_LOG" "$ARCHIVED" && log "прошлый лог отодвинут: $ARCHIVED"
fi
log "эволюция: лог $RUN_LOG"
if [ -n "${ALPHA_LLM_COST_LEDGER:-}" ]; then
  mkdir -p "$EXP_DIR/monitor"
  setsid env "${RUN_ENV[@]}" "$PYBIN" scripts/watch_llm_cost.py --checkpoint-dir "$ALPHA_CHECKPOINT_DIR" \
    >> "$EXP_DIR/monitor/cost_watch.log" 2>&1 < /dev/null &
fi
env "${RUN_ENV[@]}" "${RUN_ARGV[@]}" >> "$RUN_LOG" 2>&1 &
PID=$!
echo "$PID" > "experiments/logs/${NAME}_run.pid"
log "PID $PID (redis :$PORT), жду завершения"
OBSERVER=""
if [ "${ALPHA_OBSERVE_EPOCHS:-0}" = 1 ]; then
  setsid env "${RUN_ENV[@]}" "$PYBIN" scripts/observe_robust.py --exp "$EXP_ID" --watch \
    >> "$EXP_DIR/observer.log" 2>&1 &
  OBSERVER=$!
  echo "$OBSERVER" > "$EXP_DIR/observer.pid"
fi

# Папка эксперимента обновляется ПО ХОДУ прогона: раз в REFRESH_SEC живой архив redis
# выкладывается в experiments/exp_N/all_elites вместе с SUMMARY.md, где видно число
# сохранённых программ, валидных факторов, лучший фитнес и покрытие ниш. Снимок только
# читает redis, поэтому эволюции не мешает; первый делается через минуту после старта,
# чтобы папка не стояла пустой. Цикл живёт ровно столько, сколько живёт процесс прогона.
REFRESH_SEC=${ALPHA_REFRESH_SEC:-600}
(
  sleep 60
  while kill -0 "$PID" 2>/dev/null; do
    env "${RUN_ENV[@]}" ALPHA_REDIS_HOST=127.0.0.1 "ALPHA_REDIS_PORT=$PORT" \
        "$PYBIN" scripts/build_experiment.py --exp "$EXP_ID" --redis-db 0 \
        --prefix alpha_factors >> "$EXP_DIR/refresh.log" 2>&1 || true
    sleep "$REFRESH_SEC"
  done
) &
REFRESHER=$!
log "снимки архива в $EXP_DIR каждые ${REFRESH_SEC} с (PID $REFRESHER)"

# Скрипт владеет процессом, поэтому ждём его PID, без опроса pgrep.
wait "$PID"; RUN_RC=$?
kill "$REFRESHER" 2>/dev/null || true
if [ "$RUN_RC" = 0 ]; then
  log "эволюция завершена штатно"
else
  log "эволюция завершилась с кодом $RUN_RC, постобработку всё равно запускаю (архив уже есть)"
fi

# Снимок сразу после эволюции, до постобработки: она читает архив, но не пишет его, а
# держать несколько гигабайт единственной копией в памяти на всё время stage2/stage3 нет
# причины. Периодические save в redis.conf покрывают падение по ходу прогона, этот вызов
# фиксирует финальное состояние.
log "снимок архива на диск"
"$PYBIN" - "$PORT" "$RUNTIME" <<'PY' || log "снимок не удался (архив остаётся в памяти redis)"
import pathlib, sys, time, redis
port, runtime = int(sys.argv[1]), pathlib.Path(sys.argv[2])
r = redis.Redis(host="127.0.0.1", port=port, socket_connect_timeout=5, socket_timeout=900)
# Периодический снимок (save 300 100 / 60 10000 в конфиге выше) мог начаться за секунды до
# конца прогона, и тогда синхронный SAVE отвечает "Background save already in progress" и
# не делает НИЧЕГО: на exp_106 (2026-07-29) архив так и остался только в памяти. Уцелел он
# лишь потому, что постобработка читает живой redis; при падении процесса эволюции до
# постобработки прогон пропал бы целиком. Поэтому сначала дожидаемся форка, потом просим
# снимок. Ожидание ограничено: висеть здесь дольше, чем шла эволюция, бессмысленно.
deadline = time.monotonic() + 900
while r.info("persistence").get("rdb_bgsave_in_progress"):
    if time.monotonic() > deadline:
        raise TimeoutError("фоновый снимок redis не завершился за 900 с")
    time.sleep(2)
r.save()
rdb = next(iter(runtime.glob("*.rdb")), None)
size = f"{rdb.stat().st_size / 2**20:.0f} МБ" if rdb else "файл не найден"
print(f"  ключей {r.dbsize()}, файл {rdb} ({size})")
PY

if [ "${ALPHA_DRAFT_ONLY:-0}" = 1 ]; then
  "$PYBIN" - "$EXP_DIR" "$EPOCHS" "$RUN_RC" <<'PY'
import json,sys
from pathlib import Path
exp=Path(sys.argv[1]); expected=int(sys.argv[2]); rc=int(sys.argv[3])
finished=json.loads((exp/"checkpoints/engine_finished.json").read_text())
ok=rc==0 and finished["generations"]==expected and not finished.get("error") and not finished.get("export_errors")
(exp/"performance_draft_finished.json").write_text(json.dumps({"complete":ok,"planned_epochs":expected,"final_test_opened":False,"engine":finished},indent=2))
sys.exit(0 if ok else 1)
PY
  exit "$?"
fi
if [ "${ALPHA_OBSERVE_EPOCHS:-0}" = 1 ]; then
  printf -v FINAL_CHECKPOINT 'epoch_%03d.json' "$EPOCHS"
  if [ "$RUN_RC" != 0 ] || [ ! -f "$EXP_DIR/checkpoints/$FINAL_CHECKPOINT" ]; then
    log "$EPOCHS эпох не завершены: отчётный тест не открываю; архив сохранён"
    exit 1
  fi
fi
log "постобработка: ${POSTRUN_ARGV[*]}"
"${POSTRUN_ARGV[@]}"; POST_RC=$?

if [ "$POST_RC" = 0 ]; then
  log "готово: эксперимент $EXP_DIR, графики $EXP_DIR/plots, redis :$PORT, контракт $CONTRACT"
else
  log "ОШИБКА постобработки (код $POST_RC): эволюция сохранена в $EXP_DIR; итоговый отчёт не завершён"
fi
log "остановить redis и освободить память: scripts/stop_alpha.sh --name $NAME --shutdown"
[ "$RUN_RC" = 0 ] || exit "$RUN_RC"
exit "$POST_RC"
