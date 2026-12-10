#!/usr/bin/env bash
# Единственный лончер эволюции альфа-факторов. Запускает ОДИН прогон: сборка контракта
# задачи, redis, эволюция, постобработка. Параметры прогона задаются ключами командной
# строки, а при их отсутствии скрипт спрашивает их в диалоге.
#
# По умолчанию работает в текущем терминале. --tmux создаёт detached-сессию
# alpha_<name>, которая переживает разрыв SSH. --cpus N ограничивает всё дерево
# процессов N доступными логическими CPU на Linux; --dags и --parallel управляют очередями.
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
#     --epochs 100 --candidates 40 --parallel 25 --objective ic
set -u
ORIGINAL_ARGS=("$@")
B="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"  # корень репо от самого скрипта, без привязки к машине
cd "$B"
PYBIN="${ALPHA_PYTHON:-.venv/bin/python}"
PREFLIGHT_CHECKED=0
# Redis: явный путь, системный PATH, затем локальное окружение.
RS="${ALPHA_REDIS_SERVER:-$(command -v redis-server || true)}"
if [ -z "$RS" ] && [ -x "$B/.venv/bin/redis-server" ]; then RS="$B/.venv/bin/redis-server"; fi
# Панель, на которой будет считаться оценка: то же значение по умолчанию, что и в
# src/foundation/panel_loader.py. Нужно паспорту прогона, чтобы отпечаток брался с тех
# самых файлов, которые прочитает симуляция.
PANEL_DIR="${ALPHA_PANEL_DIR:-data/panel_ready_v2}"
log(){ echo "[run_alpha $(date '+%m-%d %H:%M:%S')] $*"; }
die(){ echo "FATAL: $*" >&2; exit 1; }

usage(){
  cat <<'EOF'
scripts/run_alpha.sh [--name <expN|N>] [--model <vendor/model>] [--epochs <N>]
                     [--candidates <N>] [--parallel <N>] [--objective <metric>]
                     [--seeds <pool>] [--dags <N>] [--contour <daily|intraday_hour>]
                     [--fit-exclude <spec|manifest.json>] [--fit-exclude-embargo <N>]
                     [--evaluation-end <YYYY-MM-DD|none>]
                     [--config <run.yaml>] [--keep-redis]
                     [--open-holdout] [--resume] [--no-postrun] [--dry-run] [--help]

Запускается один прогон. Значения по умолчанию повторяют эталонный прогон exp_22
(experiments/exp_22/run_meta.json). В терминале недостающие ключи спрашиваются в диалоге
с этими дефолтами; при запуске из другого скрипта или из cron пропущенный ключ молча
берёт дефолт. Обязателен только --name.

  --tmux            запуск в фоновой tmux-сессии alpha_expN; без флага — текущий терминал
  --cpus N          Linux: ограничить весь прогон N доступными логическими CPU (не физическими
                    ядрами); без флага affinity ОС не меняется; BLAS всегда в один поток
  --grid-mode MODE  fixed (по умолчанию) или seeds: адаптировать MAP-Elites по train-оценкам
                    сидов один раз, затем заморозить. docs/grid.md
  --archive-grid A,B,C  ручное число ячеек по трём осям; в seeds — верхние пределы
                    (по умолчанию 8,10,6; числа 1..100, всего не более 100000 ячеек)
  --random-seed N   seed Python/NumPy, 0..4294967295, по умолчанию 42; LLM не детерминирован
  --portfolio-oos   включить наблюдаемый тест OOS в finale и каждую заданную контрольную точку
  --portfolio-weighting topk|linear_raw   правило весов акций в итоговой VWAP-книге
  --portfolio-every-epochs N  каждые N завершённых эпох считать допуск и портфель на IS и VAL
  --checkpoint-seconds N  период Redis-снимков при изменениях, 10..3600 с; по умолчанию 60
  --trade-saturday BOOL true/false: разрешить сделки в субботу (по умолчанию false)
  --trade-sunday BOOL   true/false: разрешить сделки в воскресенье (по умолчанию false)
  --sunday-metrics BOOL true/false: включать воскресные наблюдения в статистики (по умолчанию true)
                    полный PnL и просадка учитываются каждый бар в обоих режимах
  --cell-capacity N число разных кандидатов в одной ячейке, 1…32 (по умолчанию 1);
                    при N>1 включается внешний адаптер архива; см. docs/grid.md
  --cell-max-corr X порог сходства: |corr| рангов train-сигналов >= X означает клон;
                    число (0,1], по умолчанию 0.95; действует при --cell-capacity > 1
  --config FILE     конфиг прогона (образец configs/run.yaml): значения подставляются только
                    туда, где их не задал ключ (ключ > конфиг > умолчания). Секции
                    evaluation_book и universe уходят переменными ALPHA_* в эволюцию, контракт
                    и стадии; копия файла кладётся в experiments/exp_N/run_config.yaml
  --init-from K     дообучение: стартовый пул собирается из альф прогона exp_K
                    (scripts/build_seed_pool_from_exp.py) в src/seed_pools/warm_exp<N>; вырез
                    окон обязан совпасть с вырезом exp_K. Паспорт пишет init.mode=warm_start
  --init-top N      сколько лучших по оценке альф exp_K взять (по умолчанию 50)
  --init-by B       objective (N лучших по оценке, по умолчанию) или stage2 (допущенные
                    стадией 2 exp_K)
  --keep-redis      не гасить redis после постобработки (по умолчанию он гасится, архив
                    остаётся снимком .rdb в .redis_runtime_<name>, --resume его поднимет)
  --name expN|N     номер прогона; стадии постобработки принимают --exp <int>, поэтому
                    имя обязано быть числом (папка experiments/exp_<N>)
  --model id        ID модели настроенного провайдера; уходит в ALPHA_LLM_MODEL;
                    по умолчанию google/gemini-3.1-flash-lite
  --epochs N        общий порог остановки поиска, в том числе при --resume; целое >=1
                    финальная обработка уже запущенных задач может добавить служебную эпоху
                    (max_generations, без конфига 100, в configs/run.yaml 50)
  --candidates N    порог обработанных программ для обновления архива; целое >=1,
                    по умолчанию 40. Это не строгий лимит новых альф или запросов LLM
  --parallel N      мутаций одновременно в работе; целое >=1, по умолчанию 25
                    (engine_config.max_in_flight). Это не число CPU
  --objective metric  оценка прогона, по умолчанию ic (= f2_ic); набор берётся из
                    src/alpha_factors/validate.py
  --objective-file FILE.py  функция evaluate и DESCRIPTION для --objective custom; копируется в контракт
  --evaluation-costs MODE  net (по умолчанию) или gross: учитывать комиссию в книге оценки
  --report-costs MODE  net, gross или both (по умолчанию): режимы итоговых графиков
  --seeds pool      пул альфа-факторов под src/seed_pools (по умолчанию alpha_448)
  --evaluation-book B  книга, с которой оценка берёт числа: b1 (по умолчанию,
                    long-only top-k/drop-n) или b2 (бета-нейтральная, Э-4). Меняет только
                    f1_net_pnl и f5_martin; custom получает обе книги; f2/f3/f4 книгу не читают
  --dags N          графов оценки одновременно; целое >=1, влияет на CPU/RAM
                    (max_concurrent_dags, без конфига 12, в configs/run.yaml 24)
  --panel-dir DIR   каталог панели train/val/test.parquet (ALPHA_PANEL_DIR);
                    стандарт daily: data/panel_ready_v2, intraday_hour: data/panel_hourly_ready
  --extra-columns P столбцы панели с префиксом P (например nhf_) видны альфам и описаны в
                    промпте (ALPHA_PANEL_EXTRA_PREFIX); без ключа набор столбцов прежний
  --turnover-penalty X
                    штраф за оборот в оценке (ALPHA_TURNOVER_PENALTY). Без ключа действует
                    значение протокола П-16; с ключом это объявленное отступление, оно
                    пишется в run_meta.json (turnover_penalty_declared)
  --metrics-interval N
                    период MetricsTracker в секундах (по умолчанию 120). Штатные 5
                    заставляют перечитывать весь архив каждые 5 секунд и упирают
                    прогон в одно ядро; на числа прогона период не влияет
  --log-level L     уровень лога эволюции (по умолчанию INFO). DEBUG добавляет
                    трассировку каждой стадии каждого DAG и раздувает лог в разы
  --contour C       контур данных и тайминга: daily (по умолчанию, дневная панель,
                    исполнение по клоузу t+1) или intraday_hour (часовая панель
                    data/panel_hourly_ready, сигнал по клоузу часа h, исполнение по опену
                    часа h+1, результат по опену h+2; комиссия задана evaluation_book.fee_bps; книга B2 переключается на top_k=3/n_drop=2).
                    Свой путь панели задаётся --panel-dir или data.panel_dir в YAML.
                    intraday_hour выставляет: ALPHA_PANEL_DIR=data/panel_hourly_ready без своего пути,
                    ALPHA_EVAL_RESAMPLE=1h, ALPHA_EVAL_LAG=decide_t_trade_t1_open,
                    ALPHA_ANNUAL_BARS=2458, ALPHA_B2_TOPK=3, ALPHA_B2_NDROP=2
  --fit-exclude S   вырез окон из окна обучения (задача В-1): либо строка
                    "2014-04:2014-06,2015-07:2015-09", либо путь к манифесту розыгрыша
                    scripts/cutout_windows.py (берётся поле alpha_fit_exclude). Уходит в
                    ALPHA_FIT_EXCLUDE; окна и отпечаток манифеста пишутся в паспорт
  --fit-exclude-embargo N
                    баров эмбарго с каждой стороны каждой дыры, скрываемых от эволюции
                    ДОПОЛНИТЕЛЬНО (по умолчанию 0). Окно допуска стадии 2 не расширяет
  --fit-exclude-manifest FILE
                    служебный: передать путь исходного манифеста во вложенный запуск
                    для записи происхождения; сами окна задаются через --fit-exclude
  --evaluation-end D   правый край окна обучения; none снимает отсечку и даёт эволюции всю
                    панель train_val минус вырез. По умолчанию значение из
                    data.train_end / ALPHA_TRAIN_END (без настройки 2022-12-31); ЛЮБОЕ другое
                    значение — осознанное отклонение от П-7, и оно попадает в паспорт
  --redis-port N    служебный: порт уже выбран и забронирован внешним вызовом, взять
                    именно его. Руками задавать не нужно, лончер проставляет сам
  --open-holdout    вскрыть выборку 2025+ (один раз на номер эксперимента)
  --resume          продолжить прогон: тот же redis и тот же номер эксперимента
  --prompt-pack DIR   проверенный неизменяемый пакет Наблы для данного прогона; требует --config
  --no-postrun      не звать scripts/postrun_alpha.sh после эволюции. Прогон кончается
                    снимком архива на диск, redis остаётся поднятым. Нужен кампании
                    розыгрышей (scripts/cutout_campaign.py): она считает свои стадии
                    сама, с другим набором порогов, и лишний прогон стадии 2 на вырезе
                    стоит дороже самой эволюции
  --prompt-pack-id SHA  сверить с идентификатором из preview
  --dry-run         напечатать план и выйти, ничего не запуская
  -h, --help        показать эту справку и выйти

Совместимые названия: --fitness = --objective, --fitness-book = --evaluation-book,
--fitness-end = --evaluation-end; --init-by fitness = --init-by objective.
Отключённые ключи --walkforward, --wf-lookback и --wf-test завершаются ошибкой.
Полный справочник с соответствием YAML: docs/configuration.md, раздел «Все флаги запуска».
EOF
}

NAME=""; MODEL=""; EPOCHS=""; CANDIDATES=""; PARALLEL=""; DAGS=""; FIT=""; METRICS_INTERVAL=""; LOG_LEVEL=""
OBJECTIVE_FILE=""; EVALUATION_COSTS=""; REPORT_COSTS=""
# Дефолты повторяют эталонный прогон exp_22 (experiments/exp_22/run_meta.json):
# f2_ic на книге b1, 100 эпох, 40 кандидатов за эпоху, 25 мутаций в работе, 12 DAG.
# Дефолт портфеля бэктеста k=3/n_drop=2 живёт в scripts/backtest.py и сюда НЕ переносится:
# ALPHA_TK_TOPK/ALPHA_TK_NDROP в окружении эволюции меняют карту метрик и гейт is_valid
# каждого кандидата (validate.py, вызов simulate_topk_dropout) и ломают сопоставимость
# с exp_22, чья оценка считалась на книге k=10/n_drop=1.
DEF_MODEL="google/gemini-3.1-flash-lite"
DEF_EPOCHS=100
DEF_CANDIDATES=40
DEF_PARALLEL=25
DEF_FIT="ic"        # псевдоним f2_ic (см. _FITNESS_ALIASES в validate.py)
DEF_DAGS=12         # 56 ядер дают nproc/4=14; вся серия Э-3 считалась на 12
# Как часто MetricsTracker перечитывает ВЕСЬ архив ради скаляров телеметрии.
# Штатные 5 секунд (metrics_tracker.py:76) на большом архиве душат прогон: тикер делает
# mget по всем виденным программам, а _safe_deserialize (redis_program_storage.py:147)
# разбирает JSON каждой ЦЕЛИКОМ, и лишь потом Program.from_dict выбрасывает исключённые
# поля. Замер на exp902: 1235 программ, 1.88 ГБ в redis — около 1.8 ГБ разбора каждые
# 5 секунд в том самом единственном процессе, который и упирается в ядро. На числа
# прогона не влияет: тикер пишет только скаляры и строку best= в логе эпохи.
DEF_METRICS_INTERVAL=120
# Уровень лога эволюции. На DEBUG прогон писал 165 тысяч строк за 37 минут (26 МБ), и пишет
# их тот же процесс, который упирается в ядро. На INFO остаётся всё, по чему прогон читают:
# строки эпох, FRONTIER IMPROVED/NEW CELL, отказы акцептора. Уходит трассировка стадий DAG.
DEF_LOG_LEVEL="INFO"
# Пустое значение значит «ключом не задано»: так блок --config ниже отличает ключ от
# умолчания и не перебивает ключ. Умолчания подставляются после конфига (блок ниже).
DEF_SEEDS="alpha_448"; SEEDS=""   # WF/WF_LOOKBACK/WF_TEST убраны вместе с ключом --walkforward
DEF_FITBOOK="b1"; FITBOOK=""      # книга оценки: b1 (Э-3) или b2 (Э-4, только f1 и f5)
CONTOUR=""     # daily или intraday_hour (часовая панель, тайминг по опенам); YAML data.contour
# Вырез окон (В-1). Пустая строка = прежнее поведение, ни один прогон до 2026-09 её не
# задавал, поэтому exp11/exp12/exp_22 остаются сопоставимыми.
FIT_EXCLUDE=""; FIT_EXCLUDE_SRC=""; FIT_EXCLUDE_EMBARGO=""; FITNESS_END_ARG=""
TURNOVER_PENALTY_ARG=""; PANEL_DIR_ARG=""; EXTRA_COLUMNS_ARG=""
USE_TMUX=0; CPUS=""; TRADE_SATURDAY=""; TRADE_SUNDAY=""; SUNDAY_METRICS=""
GRID_MODE=""; GRID_ARG=""; RANDOM_SEED=""; CHECKPOINT_SECONDS=""
CELL_CAPACITY=""; CELL_MAX_CORR=""; PORTFOLIO_EVERY=""; PORTFOLIO_WEIGHTING=""; PORTFOLIO_OOS=""
OPEN_HOLDOUT=0; RESUME=0; DRY=0; PORT_ARG=""; NO_POSTRUN=0
# Конфиг прогона (--config): путь, переменные ALPHA_* из него для RUN_ENV, набор порогов
# стадии 2, признак «--no-postrun задан ключом» (ключ сильнее конфига), --keep-redis.
PROMPT_PACK=""
PROMPT_PACK_EXPECTED=""
CONFIG_ARG=""; CFG_ENV=(); GATES_CFG=""; NO_POSTRUN_CLI=""; KEEP_REDIS=""
# Дообучение (--init-from): родительский прогон, сколько альф и по какому правилу брать.
INIT_FROM=""; INIT_TOP=""; INIT_BY=""
while [ $# -gt 0 ]; do
  case "$1" in
    --portfolio-oos|--tmux|--keep-redis|--open-holdout|--resume|--no-postrun|--dry-run|-h|--help) ;;
    --*) [ $# -ge 2 ] && [[ "$2" != --* ]] || die "$1: требуется значение (см. --help)" ;;
  esac
  case "$1" in
    --cell-capacity) CELL_CAPACITY="$2"; shift 2 ;;
    --cell-max-corr) CELL_MAX_CORR="$2"; shift 2 ;;
    --grid-mode) GRID_MODE="$2"; shift 2 ;;
    --archive-grid) GRID_ARG="$2"; shift 2 ;;
    --random-seed) RANDOM_SEED="$2"; shift 2 ;;
    --portfolio-oos) PORTFOLIO_OOS=1; shift ;;
    --portfolio-weighting) case "$2" in topk|linear_raw) ;; *) die "--portfolio-weighting: topk или linear_raw" ;; esac
      PORTFOLIO_WEIGHTING="$2"; shift 2 ;;
    --portfolio-every-epochs) [[ "$2" =~ ^[1-9][0-9]*$ ]] || die "--portfolio-every-epochs: нужно целое N >= 1"; PORTFOLIO_EVERY="$2"; shift 2 ;;
    --checkpoint-seconds) CHECKPOINT_SECONDS="$2"; shift 2 ;;
    --tmux) USE_TMUX=1; shift ;;
    --cpus) CPUS="${2:-}"; shift 2 ;;
    --trade-saturday) TRADE_SATURDAY="${2:-}"; shift 2 ;;
    --trade-sunday) TRADE_SUNDAY="${2:-}"; shift 2 ;;
    --sunday-metrics) SUNDAY_METRICS="${2:-}"; shift 2 ;;
    --name)         NAME="${2:-}"; shift 2 ;;
    --model)        MODEL="${2:-}"; shift 2 ;;
    --epochs)       EPOCHS="${2:-}"; shift 2 ;;
    --candidates)   CANDIDATES="${2:-}"; shift 2 ;;
    --parallel)     PARALLEL="${2:-}"; shift 2 ;;
    --dags)         DAGS="${2:-}"; shift 2 ;;
    --metrics-interval) METRICS_INTERVAL="${2:-}"; shift 2 ;;
    --log-level)    LOG_LEVEL="${2:-}"; shift 2 ;;
    --objective|--fitness)      FIT="${2:-}"; shift 2 ;;
    --objective-file) OBJECTIVE_FILE="${2:-}"; shift 2 ;;
    --evaluation-costs) EVALUATION_COSTS="${2:-}"; shift 2 ;;
    --report-costs) REPORT_COSTS="${2:-}"; shift 2 ;;
    --seeds)        SEEDS="${2:-}"; shift 2 ;;
    --evaluation-book|--fitness-book) FITBOOK="${2:-}"; shift 2 ;;
    --contour)      CONTOUR="${2:-}"; shift 2 ;;
    --fit-exclude)  FIT_EXCLUDE="${2:-}"; shift 2 ;;
    --fit-exclude-embargo) FIT_EXCLUDE_EMBARGO="${2:-}"; shift 2 ;;
    # служебный: внешний вызов уже разобрал манифест, внутреннему нужен только путь
    # для паспорта прогона
    --fit-exclude-manifest) FIT_EXCLUDE_SRC="${2:-}"; shift 2 ;;
    --evaluation-end|--fitness-end)  FITNESS_END_ARG="${2:-}"; shift 2 ;;
    --turnover-penalty) TURNOVER_PENALTY_ARG="${2:-}"; shift 2 ;;
    --panel-dir)    PANEL_DIR_ARG="${2:-}"; shift 2 ;;
    --extra-columns) EXTRA_COLUMNS_ARG="${2:-}"; shift 2 ;;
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
    --prompt-pack-id) PROMPT_PACK_EXPECTED="${2:?--prompt-pack-id requires a SHA-256}"; shift 2 ;;
    --prompt-pack)  PROMPT_PACK="${2:?--prompt-pack requires a directory}"; shift 2 ;;
    --config)       CONFIG_ARG="${2:-}"; shift 2 ;;
    --init-from)    INIT_FROM="${2:-}"; shift 2 ;;
    --init-top)     INIT_TOP="${2:-}"; shift 2 ;;
    --init-by)      INIT_BY="${2:-}"; shift 2 ;;
    --keep-redis)   KEEP_REDIS=1; shift ;;
    --open-holdout) OPEN_HOLDOUT=1; shift ;;
    --resume)       RESUME=1; shift ;;
    --no-postrun)   NO_POSTRUN=1; NO_POSTRUN_CLI=1; shift ;;
    --dry-run)      DRY=1; shift ;;
    -h|--help)      usage; exit 0 ;;
    *) echo "неизвестный ключ: $1" >&2; usage >&2; exit 2 ;;
  esac
done

is_pos_int(){ case "${1:-}" in ''|*[!0-9]*) return 1 ;; *) [ "$1" -ge 1 ] ;; esac; }
is_nonneg_int(){ case "${1:-}" in ''|*[!0-9]*) return 1 ;; *) [ "$1" -ge 0 ] ;; esac; }
is_exp_name(){ # exp20 или 20
  local n="${1:-}"; n="${n#exp}"
  case "$n" in ''|*[!0-9]*) return 1 ;; *) return 0 ;; esac
}

[ -x "$PYBIN" ] || die "нет интерпретатора $PYBIN"

# --- конфиг прогона: заполняет только то, чего не задал ключ (ключ > конфиг > DEF_*) ---
# Значения ложатся в те же переменные, что и ключи, поэтому проверки, FINAL_ARGS и вложенный
# вызов в tmux дальше по скрипту ничего о конфиге не знают. Секции evaluation_book и universe
# экспортируются в эту оболочку (их читают сборка контракта, паспорт и постобработка) и
# собираются в CFG_ENV для строки запуска эволюции. Стоит ДО диалога: с --config диалог
# спрашивает только недостающее, обычно один --name.
if [ -n "$CONFIG_ARG" ]; then
  [ -f "$CONFIG_ARG" ] || die "--config: нет файла $CONFIG_ARG"
  CFG=$("$PYBIN" scripts/run_config.py "$CONFIG_ARG") || die "--config $CONFIG_ARG: не разбирается"
  while IFS='=' read -r k v; do
    [ -n "$k" ] || continue
    case "$k" in
      PORTFOLIO_EVERY|PORTFOLIO_OOS|PORTFOLIO_WEIGHTING|CONTOUR|MODEL|EPOCHS|CANDIDATES|PARALLEL|DAGS|FIT|FITBOOK|SEEDS|FIT_EXCLUDE|FIT_EXCLUDE_EMBARGO|KEEP_REDIS|INIT_FROM|INIT_TOP|INIT_BY|OBJECTIVE_FILE|EVALUATION_COSTS|REPORT_COSTS|CPUS|TRADE_SATURDAY|TRADE_SUNDAY|SUNDAY_METRICS|GRID_MODE|RANDOM_SEED|CHECKPOINT_SECONDS|CELL_CAPACITY|CELL_MAX_CORR)
        [ -n "${!k}" ] || printf -v "$k" '%s' "$v" ;;
      TURNOVER_PENALTY) [ -n "$TURNOVER_PENALTY_ARG" ] || TURNOVER_PENALTY_ARG="$v" ;;
      PANEL_DIR)        [ -n "$PANEL_DIR_ARG" ]        || PANEL_DIR_ARG="$v" ;;
      EXTRA_COLUMNS)    [ -n "$EXTRA_COLUMNS_ARG" ]    || EXTRA_COLUMNS_ARG="$v" ;;
      FITNESS_END)      [ -n "$FITNESS_END_ARG" ]      || FITNESS_END_ARG="$v" ;;
      GATES)            GATES_CFG="$v" ;;
      NO_POSTRUN)       [ -n "$NO_POSTRUN_CLI" ] || NO_POSTRUN="$v" ;;
      ALPHA_*)
        # Явные значения YAML сильнее унаследованного окружения.
        export "$k=$v"
        CFG_ENV+=("$k=${!k}") ;;
      *) die "--config: неизвестная переменная $k из scripts/run_config.py" ;;
    esac
  done <<< "$CFG"
  log "конфиг прогона: $CONFIG_ARG"
fi

# Effective public settings; copied into tmux, the run passport and resume checks.
GRID_MODE=${GRID_MODE:-fixed}; RANDOM_SEED=${RANDOM_SEED:-42}; CHECKPOINT_SECONDS=${CHECKPOINT_SECONDS:-60}
CELL_CAPACITY=${CELL_CAPACITY:-1}; CELL_MAX_CORR=${CELL_MAX_CORR:-0.95}
[[ "$CELL_CAPACITY" =~ ^[0-9]+$ ]] || die "--cell-capacity: целое число 1…32"
export ALPHA_CELL_CAPACITY="$CELL_CAPACITY" ALPHA_CELL_MAX_CORR="$CELL_MAX_CORR"
PYTHONPATH=src "$PYBIN" -c 'from alpha_runtime.cell_archive import policy; policy()' || die "неверные --cell-capacity/--cell-max-corr"
CELL_CAPACITY=$((10#$CELL_CAPACITY))
case "$GRID_MODE" in fixed|seeds) : ;; *) die "--grid-mode: fixed или seeds" ;; esac
is_nonneg_int "$RANDOM_SEED" && [ "$RANDOM_SEED" -le 4294967295 ] || die "--random-seed: целое 0..4294967295"
is_pos_int "$CHECKPOINT_SECONDS" && [ "$CHECKPOINT_SECONDS" -ge 10 ] && [ "$CHECKPOINT_SECONDS" -le 3600 ] || die "--checkpoint-seconds: целое 10..3600"
GRID_LIMITS=$(PYTHONPATH=src "$PYBIN" -c 'import json,sys; from foundation.seed_grid import grid_limits; v=sys.argv[1].strip(); print(json.dumps(grid_limits(json.loads(v if v.startswith("[") else "["+v+"]"))))' "${GRID_ARG:-${ALPHA_ARCHIVE_GRID:-[8,10,6]}}") || die "--archive-grid: нужны три целых числа, например 8,10,6"
export ALPHA_ARCHIVE_GRID="$GRID_LIMITS" ALPHA_RANDOM_SEED="$RANDOM_SEED" PYTHONHASHSEED="$RANDOM_SEED"
"$PYBIN" -c 'import json,math,os; n=math.prod(json.loads(os.environ["ALPHA_ARCHIVE_GRID"]))*int(os.environ["ALPHA_CELL_CAPACITY"]); raise SystemExit(0 if n<=100000 else "сетка × cell-capacity: максимум 100000 мест")' || die "уменьшите сетку или вместимость ячейки"

# Bind before preflight so validation, engine workers and postrun share the same limit.
if [ -n "$CPUS" ]; then
  is_pos_int "$CPUS" || die "--cpus: нужно целое >=1"
  if [ "$DRY" != 1 ] && [ "${ALPHA_CPU_BOUND:-}" != "$CPUS" ]; then
    exec "$PYBIN" scripts/with_cpu_limit.py "$CPUS" bash scripts/run_alpha.sh "${ORIGINAL_ARGS[@]}"
  fi
fi
TRADE_SATURDAY="${TRADE_SATURDAY:-${ALPHA_TRADE_SATURDAY:-false}}"
TRADE_SUNDAY="${TRADE_SUNDAY:-${ALPHA_TRADE_SUNDAY:-false}}"
SUNDAY_METRICS="${SUNDAY_METRICS:-${ALPHA_SUNDAY_METRICS:-true}}"
for v in TRADE_SATURDAY TRADE_SUNDAY SUNDAY_METRICS; do
  case "${!v}" in true|false|0|1) : ;; *) die "$v: ожидается true или false" ;; esac
done
export ALPHA_TRADE_SATURDAY="$TRADE_SATURDAY" ALPHA_TRADE_SUNDAY="$TRADE_SUNDAY" ALPHA_SUNDAY_METRICS="$SUNDAY_METRICS"

pools_list(){ # имена пулов альфа-факторов через пробел
  local d out=""
  for d in src/seed_pools/*/; do
    d="${d%/}"; d="${d##*/}"
    case "$d" in __*|.*) continue ;; esac
    out="$out$d "
  done
  printf '%s' "$out"
}

# Набор оценок и псевдонимы читаются из validate.py, чтобы лончер и сборка контракта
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
FITSET="$(printf '%s\n' "$FITINFO" | sed -n 1p) custom"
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
    echo "Оценка, допустимые значения: $FITSET (ic = f2_ic)"
    FIT=$(ask "Оценка" "$DEF_FIT")
    in_fitset "$FIT" || echo "неизвестная оценка '$FIT'"
  done
  echo "Пулы альфа-факторов: $(pools_list)"
  [ -n "$SEEDS" ] || SEEDS="$DEF_SEEDS"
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
if [ "$RESUME" = 1 ] && [ -z "$PORTFOLIO_EVERY" ] && [ -f "experiments/exp_$EXP_ID/run_meta.json" ]; then
  PORTFOLIO_EVERY=$("$PYBIN" -c 'import json,sys; print(json.load(open(sys.argv[1])).get("portfolio_every_epochs") or "")' \
    "experiments/exp_$EXP_ID/run_meta.json") || die "не удалось прочитать интервал наблюдений"
fi

if [ "$RESUME" = 1 ] && [ -f "experiments/exp_$EXP_ID/run_meta.json" ]; then
  prior_oos=$("$PYBIN" -c 'import json,sys; print(int(json.load(open(sys.argv[1])).get("portfolio_oos", False)))' \
    "experiments/exp_$EXP_ID/run_meta.json") || die "не удалось прочитать режим OOS"
  [ "${PORTFOLIO_OOS:-$prior_oos}" = "$prior_oos" ] || die "для изменения режима OOS нужен новый номер прогона"
  PORTFOLIO_OOS="$prior_oos"
fi
PORTFOLIO_OOS=${PORTFOLIO_OOS:-0}
if [ "$PORTFOLIO_OOS" = 1 ] && [ "$OPEN_HOLDOUT" = 1 ]; then
  die "--portfolio-oos использует тест для мониторинга; --open-holdout зарезервирован для однократного открытия Stage 3"
fi

# Пропущенные ключи берут дефолты exp_22: так неинтерактивный запуск (cron, другой
# скрипт, tmux) обходится одним --name, и его команда совпадает с диалоговой.
[ -n "$MODEL" ]      || MODEL="$DEF_MODEL"
[ -n "$FIT" ]        || FIT="$DEF_FIT"
[ -n "$EPOCHS" ]     || EPOCHS="$DEF_EPOCHS"
[ -n "$CANDIDATES" ] || CANDIDATES="$DEF_CANDIDATES"
[ -n "$PARALLEL" ]   || PARALLEL="$DEF_PARALLEL"
[ -n "$DAGS" ]       || DAGS="$DEF_DAGS"
[ -n "$METRICS_INTERVAL" ] || METRICS_INTERVAL="$DEF_METRICS_INTERVAL"
[ -n "$LOG_LEVEL" ]  || LOG_LEVEL="$DEF_LOG_LEVEL"
[ -n "$SEEDS" ]      || SEEDS="$DEF_SEEDS"
[ -n "$FITBOOK" ]    || FITBOOK="$DEF_FITBOOK"
[ -n "$FIT_EXCLUDE_EMBARGO" ] || FIT_EXCLUDE_EMBARGO=0
for pair in "epochs:$EPOCHS" "candidates:$CANDIDATES" "parallel:$PARALLEL" "dags:$DAGS"; do
  key="${pair%%:*}"; val="${pair#*:}"
  is_pos_int "$val" || die "--$key '$val': нужно целое >= 1"
done

if [ -z "$INIT_FROM" ]; then
  [ -d "src/seed_pools/$SEEDS" ] || die "--seeds '$SEEDS': нет пула src/seed_pools/$SEEDS (есть: $(pools_list))"
fi
case "$FITBOOK" in b1|b2) : ;; *) die "--evaluation-book '$FITBOOK': допустимы b1 и b2" ;; esac
# Прогон «F2 на B2» был бы побитовой копией «F2 на B1»: эти три формулы считаются по
# рангам и книжной величины не содержат. Отклоняем здесь, а не в сборке контракта, чтобы
# ошибка вылезла в терминале пользователя до создания папки эксперимента.
if [ "$FITBOOK" = b2 ]; then
  case "$FIT" in
    f1_net_pnl|f5_martin|net_pnl|pnl|f1|martin|martin_recency|upi|f5|custom) : ;;
    *) die "--evaluation-book b2 бессмыслен для --objective '$FIT': формула считается по рангам и книгу не читает, прогон был бы копией прогона на b1" ;;
  esac
fi
in_fitset "$FIT" || die "--objective '$FIT': неизвестная оценка; допустимы: $FITSET"
# Канонизация псевдонима (ic -> f2_ic) до сборки контракта и паспорта: сборка контракта
# принимает только канонические имена, а паспорт прогона должен совпадать с exp_22.
FIT=$(canon_fit "$FIT")
export ALPHA_EVALUATION_COSTS="${EVALUATION_COSTS:-${ALPHA_EVALUATION_COSTS:-net}}"
export ALPHA_REPORT_COSTS="${REPORT_COSTS:-${ALPHA_REPORT_COSTS:-both}}"
case "$ALPHA_EVALUATION_COSTS" in net|gross) : ;; *) die "--evaluation-costs: допустимы net, gross" ;; esac
case "$ALPHA_REPORT_COSTS" in net|gross|both) : ;; *) die "--report-costs: допустимы net, gross, both" ;; esac
if [ "$FIT" = custom ]; then
  OBJECTIVE_FILE="${OBJECTIVE_FILE:-${ALPHA_OBJECTIVE_FILE:-}}"
  [ -f "$OBJECTIVE_FILE" ] || die "custom: нужен --objective-file FILE.py или evolution.objective_file"
  export ALPHA_OBJECTIVE_FILE="$OBJECTIVE_FILE"
  PYTHONPATH=src "$PYBIN" -c 'from foundation.objective import load_objective; load_objective()' \
    || die "custom: некорректный интерфейс функции оценки"
elif [ -n "$OBJECTIVE_FILE" ]; then
  die "--objective-file используется только с --objective custom"
fi

# --- контур intraday_hour -----------------------------------------------------------
# Часовая панель кодирует ret как total-return открытие-к-открытию, поэтому прежняя
# механика симуляторов (score.shift(1), первый заработанный бар t+2) означает на ней
# ровно контурный тайминг: сигнал по закрытию часа h, исполнение по открытию часа h+1
# с настроенной комиссией, результат по открытию часа h+2.
# Экспорт стоит до FINAL_ARGS и до записи паспорта: переменные читаются на импорте
# foundation, и их наследуют и эволюция, и постобработка внутри tmux-сессии.
#
# Таймаут DAG зависит от контура. 600 с подобраны под дневную панель (~200 тыс. строк).
# На часовой панели (~2.1 млн строк, контекст ~219 МБ на стадию) оценка одного кандидата
# в разы дольше, и при 12 одновременных DAG очередь к пулу воркеров входит в тот же
# таймаут: замер exp30 2026-08-13 дал 66 из 122 DAG убитыми по таймауту 600 с, причём
# таймаутнутая программа помечается DISCARDED без повтора (dag_runner._maintain).
DAG_TIMEOUT="${ALPHA_DAG_TIMEOUT:-600}"
CONTOUR="${CONTOUR:-daily}"
case "$CONTOUR" in
  daily)
    export ALPHA_EVAL_RESAMPLE="1d"
    export ALPHA_EVAL_LAG="decide_t_trade_t1_close"
    export ALPHA_ANNUAL_BARS="${ALPHA_ANNUAL_BARS:-252}"
    ;;
  intraday_hour)
    export ALPHA_PANEL_DIR="${PANEL_DIR_ARG:-${ALPHA_PANEL_DIR:-data/panel_hourly_ready}}"
    export ALPHA_EVAL_RESAMPLE="1h"
    export ALPHA_EVAL_LAG="decide_t_trade_t1_open"
    # среднее число часовых баров основной сессии в год на FIT-спане 2014-2022
    # масштаб из исправленного источника Exp44, см. docs/hourly.md
    export ALPHA_ANNUAL_BARS="${ALPHA_ANNUAL_BARS:-2458}"
    # книга B2 контура: рыночно-нейтральный портфель top_k=3 / n_drop=2
    export ALPHA_B2_TOPK="${ALPHA_B2_TOPK:-3}"
    export ALPHA_B2_NDROP="${ALPHA_B2_NDROP:-2}"
    # Часовая панель с NHF шире исходной; стандартных 64 МБ для контекста недостаточно.
    export GIGAEVO_MAX_OUTPUT_SIZE="${GIGAEVO_MAX_OUTPUT_SIZE:-2147483648}"
    DAG_TIMEOUT="${ALPHA_DAG_TIMEOUT:-2400}"
    PANEL_DIR="$ALPHA_PANEL_DIR"
    [ -f "$PANEL_DIR/train.parquet" ] || die "контур intraday_hour: нет $PANEL_DIR/train.parquet (соберите: $PYBIN scripts/prepare_data.py --contour intraday_hour --source data/panel_hourly_source --out data/panel_hourly_ready)"
    ;;
  *) die "--contour '$CONTOUR': допустимы daily и intraday_hour" ;;
esac

# Панель и дополнительные столбцы ключами: только для прогона, который их задал. Экспорт
# доходит до эволюции, стадий постобработки и сборки контракта (текст промпта).
if [ -n "$PANEL_DIR_ARG" ]; then
  [ -f "$PANEL_DIR_ARG/train.parquet" ] || die "--panel-dir: нет $PANEL_DIR_ARG/train.parquet"
  export ALPHA_PANEL_DIR="$PANEL_DIR_ARG"; PANEL_DIR="$PANEL_DIR_ARG"
fi
if [ -n "$EXTRA_COLUMNS_ARG" ]; then
  export ALPHA_PANEL_EXTRA_PREFIX="$EXTRA_COLUMNS_ARG"
  # Широкая панель не влезает в лимит передачи между процессами GigaEvo (64 МБ по умолчанию,
  # exp_920: 68 МБ, все сиды упали на AddContext). Лимит как у часового контура.
  export GIGAEVO_MAX_OUTPUT_SIZE="${GIGAEVO_MAX_OUTPUT_SIZE:-2147483648}"
fi

# Штраф за оборот ключом: объявленное отступление от П-16. Экспорт нужен проверке П-16,
# сборке контракта (число в тексте промпта) и паспорту прогона.
if [ -n "$TURNOVER_PENALTY_ARG" ]; then
  export ALPHA_TURNOVER_PENALTY="$TURNOVER_PENALTY_ARG" ALPHA_TURNOVER_PENALTY_DECLARED=1
fi

# --- вырез окон из окна обучения (задача В-1) ----------------------------------------
# --fit-exclude принимает и готовую строку, и путь к манифесту розыгрыша: манифест
# единственный воспроизводимый источник окон, а строка нужна для ручных прогонов и смоука.
# Строка проверяется тем же parse_exclude_windows, что применяется в build_context, чтобы
# опечатка падала ЗДЕСЬ, до запуска суток эволюции, а не молча считалась без выреза.
if [ -n "$FIT_EXCLUDE" ]; then
  # Путь, которого нет, не должен разбираться как строка окон: ошибка «bad exclude window
  # experiments/.../draw_007.json» сбивает с толку (сервер 20.10: розыгрышей там не было).
  case "$FIT_EXCLUDE" in
    */*|*.json) [ -f "$FIT_EXCLUDE" ] || die "--fit-exclude: манифеста $FIT_EXCLUDE нет (розыгрыши лежат в experiments/cutout/draws_cv2022/)" ;;
  esac
  if [ -f "$FIT_EXCLUDE" ]; then
    FIT_EXCLUDE_SRC="$FIT_EXCLUDE"
    FIT_EXCLUDE=$(PYTHONPATH=src "$PYBIN" -c '
import json, sys
m = json.load(open(sys.argv[1]))
spec = (m.get("alpha_fit_exclude") or "").strip()
if not spec:
    raise SystemExit(f"{sys.argv[1]}: нет непустого поля alpha_fit_exclude")
print(spec)
' "$FIT_EXCLUDE_SRC") || die "--fit-exclude '$FIT_EXCLUDE_SRC': не смог прочитать манифест"
  fi
  PYTHONPATH=src "$PYBIN" -c '
import sys
from foundation.splits import parse_exclude_windows
w = parse_exclude_windows(sys.argv[1])
if not w:
    raise SystemExit("--fit-exclude задан, но не содержит ни одного окна")
print(f"вырез: {len(w)} окон, {w[0][0].date()}..{w[-1][1].date()}")
' "$FIT_EXCLUDE" || die "--fit-exclude '$FIT_EXCLUDE': не разбирается"
  is_nonneg_int "$FIT_EXCLUDE_EMBARGO" || die "--fit-exclude-embargo '$FIT_EXCLUDE_EMBARGO': нужно целое >= 0"
  log "вырез окон включён: ALPHA_FIT_EXCLUDE задан, эмбарго $FIT_EXCLUDE_EMBARGO баров"
else
  FIT_EXCLUDE_EMBARGO=0
  unset ALPHA_FIT_EXCLUDE
  export ALPHA_FIT_EXCLUDE_EMBARGO=0
fi

# --evaluation-end: правый край окна обучения. none снимает отсечку целиком.
if [ -n "$FITNESS_END_ARG" ]; then
  case "$FITNESS_END_ARG" in
    none|NONE) ALPHA_FITNESS_END="" ;;
    *) ALPHA_FITNESS_END="$FITNESS_END_ARG" ;;
  esac
  export ALPHA_FITNESS_END
  log "ВНИМАНИЕ: ALPHA_FITNESS_END='$ALPHA_FITNESS_END' — отклонение от П-7, оно пишется в паспорт"
fi

# --- дообучение: стартовый пул из альф прошлого прогона ---------------------------
# Пул собирается один раз внешним вызовом в src/seed_pools/warm_exp<N> (номер ЭТОГО прогона,
# он уникален). Внутренний вызов в tmux и --resume находят его готовым. Вырез окон обязан
# совпасть с родительским: элиты родителя выбраны по оценке на барах вне его дыр, и если
# у потомка дыры другие, стадия 2 потомка судила бы его на барах, которые видел предок.
[ "$INIT_BY" = objective ] && INIT_BY=fitness
INIT_MODE=scratch; [ "$RESUME" = 1 ] && INIT_MODE=resume
if [ -n "$INIT_FROM" ]; then
  INIT_FROM="${INIT_FROM#exp}"; INIT_FROM="${INIT_FROM#_}"
  is_nonneg_int "$INIT_FROM" || die "--init-from '$INIT_FROM': нужен номер прогона"
  INIT_FROM=$((10#$INIT_FROM))
  [ -n "$INIT_TOP" ] || INIT_TOP=50
  [ -n "$INIT_BY" ]  || INIT_BY=fitness
  is_pos_int "$INIT_TOP" || die "--init-top '$INIT_TOP': нужно целое >= 1"
  case "$INIT_BY" in fitness|stage2) : ;; *) die "--init-by '$INIT_BY': допустимы objective и stage2" ;; esac
  [ "$INIT_FROM" != "$EXP_ID" ] || die "--init-from $INIT_FROM: прогон не может дообучаться от самого себя (для продолжения есть --resume)"
  PARENT="experiments/exp_$INIT_FROM"
  [ -d "$PARENT/all_elites" ] || die "--init-from $INIT_FROM: нет $PARENT/all_elites"
  [ -f "$PARENT/run_meta.json" ] || die "--init-from $INIT_FROM: нет $PARENT/run_meta.json (паспорта родителя)"
  "$PYBIN" -c '
import json, sys
fe = json.load(open(sys.argv[1])).get("fit_exclude") or {}
was = ((fe.get("spec") or "").strip(), str(fe.get("embargo_bars", 0) or 0))
now = (sys.argv[2].strip(), sys.argv[3])
if was != now:
    w, n = was[0] or "<нет>", now[0] or "<нет>"
    print(f"FATAL: у родителя вырез {w} эмбарго {was[1]}, у этого прогона {n} эмбарго {now[1]}",
          file=sys.stderr)
    sys.exit(1)
' "$PARENT/run_meta.json" "$FIT_EXCLUDE" "$FIT_EXCLUDE_EMBARGO" \
    || die "--init-from $INIT_FROM: вырез окон не совпадает с родительским (задайте в конфиге тот же fit_exclude и эмбарго, что у exp_$INIT_FROM)"
  PARENT_PANEL=$("$PYBIN" -c 'import json,sys; print(json.load(open(sys.argv[1])).get("panel_dir") or "")' "$PARENT/run_meta.json")
  if [ -n "$PARENT_PANEL" ] && [ "$PARENT_PANEL" != "$PANEL_DIR" ]; then
    log "ВНИМАНИЕ: родитель exp_$INIT_FROM считался на панели $PARENT_PANEL, этот прогон на $PANEL_DIR: альфы родителя на новой панели могут не пройти отбор (так было с элитами exp_909 на panel_iss_last)"
  fi
  WARM_POOL="warm_exp$EXP_ID"
  if [ -d "src/seed_pools/$WARM_POOL" ] && { [ -n "$PORT_ARG" ] || [ "$RESUME" = 1 ]; }; then
    :   # пул уже собран внешним вызовом или прошлым запуском этого номера
  elif [ "$DRY" = 1 ]; then
    log "[dry-run] дообучение: пул src/seed_pools/$WARM_POOL будет собран из exp_$INIT_FROM (top $INIT_TOP по $INIT_BY)"
  else
    "$PYBIN" scripts/build_seed_pool_from_exp.py --exp "$INIT_FROM" --pool "$WARM_POOL" \
        --by "$INIT_BY" --top "$INIT_TOP" --force \
      || die "--init-from $INIT_FROM: не смог собрать пул"
  fi
  SEEDS="$WARM_POOL"
  INIT_MODE=warm_start
  export ALPHA_INIT_FROM="$INIT_FROM" ALPHA_INIT_TOP="$INIT_TOP" ALPHA_INIT_BY="$INIT_BY"
  log "дообучение от exp_$INIT_FROM: пул $WARM_POOL ($INIT_BY, top $INIT_TOP)"
  [ "$INIT_BY" = stage2 ] && log "ВНИМАНИЕ: --init-by stage2: родители отобраны стадией 2 на тех же дырах, на которых будет судиться потомок; его допуск смещён вверх. Честнее --init-by objective (родители выбраны по оценке вне дыр)"
fi
export ALPHA_INIT_MODE="$INIT_MODE"

# Геометрия walk-forward фиксирована: 100/30/30; см. docs/trading.md.

# Полный набор ключей прогона после диалога и подстановки значений по умолчанию. Именно
# он уходит во вложенный запуск внутри tmux, поэтому там ничего спрашивать не нужно, а в
# логе запуска остаётся строка, которую можно повторить руками.
FINAL_ARGS=(--name "$NAME" --model "$MODEL" --epochs "$EPOCHS" --candidates "$CANDIDATES"
            --parallel "$PARALLEL" --objective "$FIT" --seeds "$SEEDS" --dags "$DAGS"
            --evaluation-book "$FITBOOK" --contour "$CONTOUR")
# --redis-port дописывается ниже, после выбора и брони порта: внутренний вызов обязан взять
# тот же порт, иначе выбор пошёл бы заново и мог совпасть с портом соседнего прогона.
# [ "$WF" = 1 ] && FINAL_ARGS+=(--walkforward --wf-lookback "$WF_LOOKBACK" --wf-test "$WF_TEST")
[ "$OPEN_HOLDOUT" = 1 ] && FINAL_ARGS+=(--open-holdout)
[ "$RESUME" = 1 ] && FINAL_ARGS+=(--resume)
# Без этой строки внешний вызов принял бы --no-postrun, а внутри tmux постобработка всё
# равно запустилась бы: ровно та же ошибка, что уже случилась с --fit-exclude.
[ "$NO_POSTRUN" = 1 ] && FINAL_ARGS+=(--no-postrun)
# Вырез окон обязан доехать до вложенного вызова. Без этих строк внешний вызов принимал
# --fit-exclude, печатал «вырез окон включён», а внутри tmux запускалась эволюция БЕЗ
# выреза: она видела бы все бары, прогон не падал бы, и подмена всплыла бы только на
# стадии 2 несоответствием паспорта. Уже разобранная строка передаётся вперёд, а не путь
# к манифесту: манифест мог бы измениться между внешним и внутренним вызовом.
if [ -n "$FIT_EXCLUDE" ]; then
  FINAL_ARGS+=(--fit-exclude "$FIT_EXCLUDE"
               --fit-exclude-embargo "$FIT_EXCLUDE_EMBARGO")
  # Путь к манифесту передаётся отдельно: сам вырез уже разобран, а паспорту нужен
  # источник и его отпечаток.
  [ -n "$FIT_EXCLUDE_SRC" ] && FINAL_ARGS+=(--fit-exclude-manifest "$FIT_EXCLUDE_SRC")
fi
[ -n "$FITNESS_END_ARG" ] && FINAL_ARGS+=(--evaluation-end "$FITNESS_END_ARG")
[ -n "$TURNOVER_PENALTY_ARG" ] && FINAL_ARGS+=(--turnover-penalty "$TURNOVER_PENALTY_ARG")
[ -n "$PANEL_DIR_ARG" ] && FINAL_ARGS+=(--panel-dir "$PANEL_DIR_ARG")
[ -n "$EXTRA_COLUMNS_ARG" ] && FINAL_ARGS+=(--extra-columns "$EXTRA_COLUMNS_ARG")
[ "$KEEP_REDIS" = 1 ] && FINAL_ARGS+=(--keep-redis)
[ -n "$INIT_FROM" ] && FINAL_ARGS+=(--init-from "$INIT_FROM" --init-top "$INIT_TOP" --init-by "$INIT_BY")
[ -n "$CPUS" ] && FINAL_ARGS+=(--cpus "$CPUS")
[ "$PORTFOLIO_OOS" != 1 ] || FINAL_ARGS+=(--portfolio-oos)
[ -z "$PORTFOLIO_WEIGHTING" ] || FINAL_ARGS+=(--portfolio-weighting "$PORTFOLIO_WEIGHTING")
[ -z "$PORTFOLIO_EVERY" ] || FINAL_ARGS+=(--portfolio-every-epochs "$PORTFOLIO_EVERY")
FINAL_ARGS+=(--trade-saturday "$TRADE_SATURDAY" --trade-sunday "$TRADE_SUNDAY" --sunday-metrics "$SUNDAY_METRICS")
FINAL_ARGS+=(--cell-capacity "$CELL_CAPACITY" --cell-max-corr "$CELL_MAX_CORR")
FINAL_ARGS+=(--grid-mode "$GRID_MODE" --archive-grid "$GRID_LIMITS" --random-seed "$RANDOM_SEED" --checkpoint-seconds "$CHECKPOINT_SECONDS")
FINAL_ARGS+=(--evaluation-costs "$ALPHA_EVALUATION_COSTS" --report-costs "$ALPHA_REPORT_COSTS")
[ "$FIT" = custom ] && FINAL_ARGS+=(--objective-file "$OBJECTIVE_FILE")
# --config дописывается ниже, после брони порта: внутрь tmux уходит копия файла из
# $RUNTIME, чтобы правка конфига между внешним и внутренним вызовом ничего не поменяла.
# Ключи из FINAL_ARGS стоят раньше и внутри побеждают конфиг, приоритет сохраняется.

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
if [ "$RESUME" = 1 ] && [ -f "$EXP_DIR/prompt_pack/manifest.json" ] && [ -z "$PROMPT_PACK" ]; then
  PROMPT_PACK="$EXP_DIR/prompt_pack"
fi
[ -z "$PROMPT_PACK_EXPECTED" ] || [ -n "$PROMPT_PACK" ] || die "--prompt-pack-id needs a pack"
if [ -n "$PROMPT_PACK" ]; then
  [ -n "$CONFIG_ARG" ] || die "--prompt-pack requires an explicit --config"
  if [ -z "${ALPHA_RUN_IN_TMUX:-}" ]; then
    for option in "${ORIGINAL_ARGS[@]}"; do
      case "$option" in
        --config|--name|--prompt-pack|--prompt-pack-id|--tmux|--resume|--dry-run) ;;
        --*) die "set $option in the run config to bind its effective value to the pack" ;;
      esac
    done
  fi
  [ "$OPEN_HOLDOUT" != 1 ] && [ "$PORTFOLIO_OOS" != 1 ] && [ -z "$INIT_FROM" ] || die "prompt trials require a frozen external seed pool and closed TEST"
  [ "$RESUME" != 1 ] || [ -f "$EXP_DIR/prompt_pack/manifest.json" ] || die "cannot change an existing legacy run to a prompt trial"
  PROMPT_PACK="$(cd "$PROMPT_PACK" && pwd -P)" || die "prompt pack missing"
  pack_info=$("$PYBIN" scripts/evolution_prompt_builder.py verify --with-mode --pack "$PROMPT_PACK") || die "invalid prompt pack"
  read -r PACK_ID PACK_MODE <<< "$pack_info"
  PROMPT_TRIAL=0
  if [ "$PACK_MODE" = benchmark ] || [ -n "${NABLA_TRIAL_BUDGET:-}" ] || [ -n "${NABLA_PROMPT_TRACE:-}" ]; then
    PROMPT_TRIAL=1
  fi
  [ -z "$PROMPT_PACK_EXPECTED" ] || [ "$PROMPT_PACK_EXPECTED" = "$PACK_ID" ] || die "prompt pack differs from selected preview"
  FINAL_ARGS+=(--prompt-pack "$PROMPT_PACK" --prompt-pack-id "$PACK_ID")
  if [ "$DRY" != 1 ]; then
    if [ "$PROMPT_TRIAL" = 1 ] || [ -n "${NABLA_MODEL_REGISTRY:-}" ]; then
      [ -n "${NABLA_MODEL_REGISTRY:-}" ] || die "a prompt benchmark requires NABLA_MODEL_REGISTRY"
      "$PYBIN" scripts/evolution_prompt_builder.py route --config "$CONFIG_ARG" --model "$MODEL" --registry "$NABLA_MODEL_REGISTRY" || die "unapproved model route"
    fi
    umask 077
  fi
fi
# Внутрь tmux уходит копия конфига из $RUNTIME (сама копия делается после брони порта, см.
# ниже); ключ добавляется здесь, чтобы сухой прогон печатал полную строку вложенного вызова.
if [ -n "$CONFIG_ARG" ] && [ -z "$PORT_ARG" ]; then
  FINAL_ARGS+=(--config "$RUNTIME/run_config.yaml")
fi

preflight(){
  PYTHONPATH=src "$PYBIN" scripts/check_environment.py --resources-only || die "недостаточно ресурсов; см. docs/troubleshooting.md"
  PYTHONPATH=src:src/gigaevo_core "$PYBIN" scripts/check_llm.py --model "$MODEL" \
    || die "не настроен доступ к LLM: см. docs/llm.md"
  if [ "$PREFLIGHT_CHECKED" != 1 ]; then
    GRID_CHECK=()
    if [ "$GRID_MODE" = seeds ] && [ "$RESUME" != 1 ] && { [ "$USE_TMUX" != 1 ] || [ -n "${ALPHA_RUN_IN_TMUX:-}" ]; }; then
      GRID_CHECK=(--calibrate-grid "$RUNTIME/grid.json" --grid-limits "$GRID_LIMITS")
    fi
    env PYTHONPATH=src:src/gigaevo_core ALPHA_FITNESS_METRIC="$FIT" ALPHA_FITNESS_BOOK="$FITBOOK" \
      ALPHA_FIT_EXCLUDE="$FIT_EXCLUDE" ALPHA_FIT_EXCLUDE_EMBARGO="$FIT_EXCLUDE_EMBARGO" \
      "$PYBIN" scripts/preflight.py --seeds "$SEEDS" --panel-dir "$PANEL_DIR" ${GRID_CHECK[@]+"${GRID_CHECK[@]}"} \
      || die "проверка данных/сидов не пройдена; исправьте указанные ошибки"
    PREFLIGHT_CHECKED=1
  fi
  [ -x "$RS" ] || die "redis-server не найден: установите Redis или задайте ALPHA_REDIS_SERVER"
  [ -x "$PYBIN" ] || die "нет интерпретатора $PYBIN"
  # Константы П-16 обязаны совпадать с зарегистрированными в протоколе. Расхождение уже
  # случалось: калибровка переписала docs/protocol/p16_calibration.json, а константа в
  # validate.py осталась прежней, и прогон ушёл бы с одним штрафом за оборот, тогда как
  # протокол описывал бы другой. Проверка стоит до первой мутации, а не в тестах, потому
  # что калибровка идёт своим темпом и файл меняется между прогоном тестов и запуском.
  PYTHONPATH=src "$PYBIN" - <<'PY' || die "константы П-16 разошлись с протоколом"
import json, os, sys
from pathlib import Path
import alpha_factors.validate as v
p = Path("docs/protocol/p16_calibration.json")
if not p.exists():
    print(f"FATAL: {p} нет: калибровка П-16 не записана", file=sys.stderr); sys.exit(1)
reg = json.loads(p.read_text()).get("registered") or {}
pairs = [("ALPHA_TURNOVER_PENALTY", v.TURNOVER_PENALTY), ("ALPHA_MARTIN_LAMBDA_D", v.MARTIN_LAMBDA_D)]
bad = []
for k, got in pairs:
    if k not in reg:
        bad.append((k, "нет в протоколе", got)); continue
    if abs(float(reg[k]) - float(got)) > 1e-12:
        if k == "ALPHA_TURNOVER_PENALTY" and os.environ.get("ALPHA_TURNOVER_PENALTY_DECLARED"):
            print(f"П-16: штраф за оборот {got!r} вместо {reg[k]!r} — объявленное отступление")
            continue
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
  echo "[dry-run] name=$NAME exp_id=$EXP_ID objective=$FIT book=$FITBOOK seeds=$SEEDS model=$MODEL contour=$CONTOUR panel=$PANEL_DIR"
  echo "[dry-run] fit_exclude=${FIT_EXCLUDE:-<нет>} embargo=$FIT_EXCLUDE_EMBARGO manifest=${FIT_EXCLUDE_SRC:-<нет>} evaluation_end=${FITNESS_END_ARG:-<дефолт П-7>}"
  echo "[dry-run] tmux=$USE_TMUX cpus=${CPUS:-unrestricted} trade_saturday=$TRADE_SATURDAY trade_sunday=$TRADE_SUNDAY sunday_metrics=$SUNDAY_METRICS"
  echo "[dry-run] epochs=$EPOCHS candidates=$CANDIDATES parallel=$PARALLEL dags=$DAGS resume=$RESUME open_holdout=$OPEN_HOLDOUT"
  echo "[dry-run] grid_mode=$GRID_MODE grid_limits=$GRID_LIMITS random_seed=$RANDOM_SEED checkpoint_seconds=$CHECKPOINT_SECONDS"
  echo "[dry-run] cell_capacity=$CELL_CAPACITY cell_max_corr=$CELL_MAX_CORR"
  [ "$GRID_MODE" = seeds ] && echo "[dry-run] фактическая сетка будет рассчитана на train перед запуском; сейчас сиды не оцениваются"
  echo "[dry-run] walk-forward: 100/30/30 из tz_walkforward, настройка геометрии отключена"
  echo "[dry-run] config=${CONFIG_ARG:-<нет>} keep_redis=${KEEP_REDIS:-0} gates=${GATES_CFG:-ensemble} env: ${CFG_ENV[*]:-<нет>}"
  [ -e "$EXP_DIR" ] && [ "$RESUME" != 1 ] && echo "[dry-run] ВНИМАНИЕ: $EXP_DIR уже существует, настоящий запуск будет отклонён"
  [ -f .env ] || echo "[dry-run] .env отсутствует; доступ LLM может быть задан окружением/фабрикой"
  echo "[dry-run] redis-server: ${RS}$([ -x "$RS" ] || echo '  <-- НЕ НАЙДЕН')"
  # Ровно эта строка перезапускается внутри tmux. Печатается потому, что ключ, забытый в
  # FINAL_ARGS, не роняет прогон, а тихо меняет его смысл (так уже случилось с --fit-exclude).
  printf '[dry-run] вложенный вызов: scripts/run_alpha.sh'; printf ' %q' "${FINAL_ARGS[@]}"; printf '\n'
fi

# --- контракт ----------------------------------------------------------------------
BUILD_CMD=("$PYBIN" scripts/build_run_contract.py --objective "$FIT" --seeds "$SEEDS"
           --evaluation-book "$FITBOOK" --contour "$CONTOUR" --out "$CONTRACT")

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
# Периодический атомарный RDB при любом изменении; контрольная точка для --resume.
save $CHECKPOINT_SECONDS 1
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
  # Блокировка на mkdir, а не на flock: flock это util-linux, на macOS его нет, и лончер
  # падал здесь ещё до первой мутации. mkdir атомарен на любой POSIX-файловой системе и
  # не требует держать открытый дескриптор. Замок снимается ловушкой на выходе, а
  # брошенный старше LOCK_STALE секунд считается протухшим: иначе убитый прогон запирал
  # бы порт навсегда.
  LOCK="$B/.redis_port.lock.d"
  LOCK_STALE=120
  lock_acquired=0
  for _ in $(seq 1 60); do
    if mkdir "$LOCK" 2>/dev/null; then
      lock_acquired=1
      break
    fi
    # Возраст замка в секундах, переносимо: BSD stat и GNU stat принимают разные ключи.
    age=$("$PYBIN" -c 'import os,sys,time;print(int(time.time()-os.stat(sys.argv[1]).st_mtime))' \
          "$LOCK" 2>/dev/null || echo 0)
    if [ "$age" -gt "$LOCK_STALE" ]; then
      log "замок $LOCK брошен $age с назад, снимаю"
      rmdir "$LOCK" 2>/dev/null || true
    fi
    sleep 1
  done
  [ "$lock_acquired" = 1 ] || die "не смог взять блокировку $LOCK за 60 с (соседний прогон бронирует порт?)"
  trap 'rmdir "$LOCK" 2>/dev/null || true' EXIT
  PORT=$(pick_port) || die "не смог выбрать порт redis"
  write_redis_conf "$PORT"
  rmdir "$LOCK" 2>/dev/null || true
  trap - EXIT
  log "redis :$PORT забронирован ($RUNTIME/redis.conf)"
fi
# Внутренний вызов внутри tmux получает готовый порт и заново его не выбирает.
[ -n "$PORT_ARG" ] || FINAL_ARGS+=(--redis-port "$PORT")
# Конфиг доезжает до вложенного вызова копией в $RUNTIME (как redis.conf): без этого внешний
# вызов принял бы --config, а эволюция внутри tmux пошла бы с умолчаниями, та же ошибка, что
# уже была с --fit-exclude. Сухой прогон файлов не создаёт.
if [ -n "$CONFIG_ARG" ] && [ -z "$PORT_ARG" ] && [ "$DRY" != 1 ]; then
  mkdir -p "$RUNTIME" && cp "$CONFIG_ARG" "$RUNTIME/run_config.yaml" || die "не смог скопировать $CONFIG_ARG в $RUNTIME"
fi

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
  # Книга, с которой оценка берёт числа (Э-4). b1 это Э-3, b2 переводит f1 и
  # f5 на бета-нейтральную книгу; поставляемая книга и таблица метрик не меняются.
  "ALPHA_FITNESS_BOOK=$FITBOOK"
  "ALPHA_LLM_MODEL=$MODEL"
  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
  PYTHONPATH=src
)
# Книга оценки и вселенная из --config: переменные уже экспортированы блоком конфига, но
# в строке запуска они стоят явно, чтобы dry-run и лог были самодостаточны (как у контура).
RUN_ENV+=(${CFG_ENV[@]+"${CFG_ENV[@]}"})
RUN_ENV+=("ALPHA_TRADE_SATURDAY=$TRADE_SATURDAY" "ALPHA_TRADE_SUNDAY=$TRADE_SUNDAY" "ALPHA_SUNDAY_METRICS=$SUNDAY_METRICS")
RUN_ENV+=("ALPHA_CELL_CAPACITY=$CELL_CAPACITY" "ALPHA_CELL_MAX_CORR=$CELL_MAX_CORR")
RUN_ENV+=("ALPHA_RANDOM_SEED=$RANDOM_SEED" "PYTHONHASHSEED=$RANDOM_SEED"
          "ALPHA_RANDOM_STATE=$RUNTIME/random_state.json" "ALPHA_RESUME=$RESUME")
RUN_ENV+=("ALPHA_EVALUATION_COSTS=$ALPHA_EVALUATION_COSTS" "ALPHA_REPORT_COSTS=$ALPHA_REPORT_COSTS")
[ "$FIT" = custom ] && RUN_ENV+=("ALPHA_OBJECTIVE_FILE=$OBJECTIVE_FILE")
[ -n "$CONFIG_ARG" ] && RUN_ENV+=("ALPHA_RUN_CONFIG=$EXP_DIR/run_config.yaml")
# Вырез окон (В-1). Переменная передаётся ТОЛЬКО когда она задана: пустая строка в
# окружении и её отсутствие для build_context равнозначны, но в строке запуска, которую
# читает человек, разница видна, и молчаливого "вырез вроде был" не возникает.
if [ -n "$FIT_EXCLUDE" ]; then
  RUN_ENV+=(
    "ALPHA_FIT_EXCLUDE=$FIT_EXCLUDE"
    "ALPHA_FIT_EXCLUDE_EMBARGO=$FIT_EXCLUDE_EMBARGO"
  )
fi
# Правый край окна обучения передаётся, только если его задали ключом: иначе действует
# значение по умолчанию из src/alpha_factors/context.py (П-7).
if [ -n "$FITNESS_END_ARG" ]; then
  RUN_ENV+=("ALPHA_FITNESS_END=$ALPHA_FITNESS_END")
fi
# Штраф за оборот ключом доезжает до эволюции только так: tmux не наследует оболочку.
if [ -n "$TURNOVER_PENALTY_ARG" ]; then
  RUN_ENV+=("ALPHA_TURNOVER_PENALTY=$TURNOVER_PENALTY_ARG")
fi
[ -n "$PANEL_DIR_ARG" ] && RUN_ENV+=("ALPHA_PANEL_DIR=$PANEL_DIR_ARG")
[ -n "$EXTRA_COLUMNS_ARG" ] && RUN_ENV+=("ALPHA_PANEL_EXTRA_PREFIX=$EXTRA_COLUMNS_ARG"
                                       "GIGAEVO_MAX_OUTPUT_SIZE=$GIGAEVO_MAX_OUTPUT_SIZE")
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
  )
fi
# Профилировщик поверх прогона. Пусто по умолчанию, на числа прогона не влияет.
# Нужен именно как РОДИТЕЛЬ процесса: на сервере kernel.yama.ptrace_scope=1 и sudo нет,
# поэтому прицепиться к уже запущенной эволюции (py-spy dump --pid) нельзя, а запустить
# её из-под py-spy можно.
#
#   ALPHA_PROFILER="/path/.venv/bin/py-spy record -f speedscope -o prof.json -s --" \
#     scripts/run_alpha.sh --name exp903 ...
#
# Строка режется по пробелам, поэтому пути с пробелами сюда не годятся.
PROFILER_ARGV=()
if [ -n "${ALPHA_PROFILER:-}" ]; then
  read -r -a PROFILER_ARGV <<< "$ALPHA_PROFILER"
fi
RUN_ARGV=(
  ${PROFILER_ARGV[@]+"${PROFILER_ARGV[@]}"}
  "$PYBIN" scripts/run_engine.py
  problem.name=alpha_factors "problem.dir=$CONTRACT" experiment=alpha_factors
  algorithm=factor_3d_roles_wide llm=openrouter
  "max_generations=$EPOCHS" redis.host=127.0.0.1 "redis.port=$PORT" redis.db=0
  "redis.resume=$RESUME_FLAG" redis_connection_pool_timeout=60 "dag_timeout=$DAG_TIMEOUT"
  "experiment_name=alpha_factors_$NAME"
  "max_concurrent_dags=$DAGS" "engine_config.max_in_flight=$PARALLEL"
  "max_mutations_per_generation=$CANDIDATES"
  "+metrics_tracker.interval=$METRICS_INTERVAL"
  "logging.level=$LOG_LEVEL"
)
if [ -n "$PROMPT_PACK" ]; then
  RUN_ARGV+=("prompts.dir=$B/$EXP_DIR/prompt_pack")
  RUN_ENV+=("NABLA_PACK_ID=$PACK_ID")
  if [ "$PROMPT_TRIAL" = 1 ]; then
    RUN_ENV+=("NABLA_PROMPT_TRACE=$B/$EXP_DIR/prompt_logs"
            "NABLA_APPROVED_BASE_URL=${ALPHA_LLM_BASE_URL:?missing configured endpoint}" "NABLA_APPROVED_MODEL=$MODEL"
            "NABLA_APPROVED_KEY_ENV=${ALPHA_LLM_API_KEY_ENV:-OPENAI_API_KEY}")
  fi
fi
if [ -n "$PORTFOLIO_EVERY" ]; then
  RUN_ARGV+=("evolution_engine._target_=alpha_runtime.portfolio_epochs.PortfolioEpochEngine")
  RUN_ENV+=("ALPHA_PORTFOLIO_EVERY=$PORTFOLIO_EVERY" "ALPHA_PORTFOLIO_DIR=$B/$EXP_DIR/portfolio_epochs")
fi
if [ "$CELL_CAPACITY" -gt 1 ]; then
  RUN_ARGV+=("evolution_strategy._target_=alpha_runtime.cell_archive.DiverseMapElites")
fi
if [ -n "${ALPHA_ARCHIVE_GRID:-}" ]; then
  RUN_ARGV+=("behavior_space.resolutions=$ALPHA_ARCHIVE_GRID")
  GRID_SIZE=$("$PYBIN" -c 'import json,math,os; print(math.prod(json.loads(os.environ["ALPHA_ARCHIVE_GRID"])))') || die "неверная archive_grid"
  RUN_ARGV+=("island_max_size=$((GRID_SIZE * CELL_CAPACITY))")
  export ALPHA_MAP_RESOLUTIONS=$("$PYBIN" -c 'import json,os; print(",".join(map(str,json.loads(os.environ["ALPHA_ARCHIVE_GRID"]))))')
  RUN_ENV+=("ALPHA_MAP_RESOLUTIONS=$ALPHA_MAP_RESOLUTIONS")
fi

# Набор порогов допуска здесь НЕ передаётся намеренно (П-8): он зафиксирован по умолчанию
# в scripts/postrun_alpha.sh (ensemble) и обязан быть одним и тем же во всех сравниваемых
# прогонах. Другой набор берётся только ручным вызовом постобработки с ключом --gates, и
# тогда его нужно повторить для каждого варианта оценки.
POSTRUN_ARGV=(
  bash scripts/postrun_alpha.sh --exp "$EXP_ID" --objective "$FIT" --evaluation-book "$FITBOOK"
  --redis-port "$PORT" --contract-dir "$CONTRACT" --run-log "$RUN_LOG"
  --contour "$CONTOUR"
)
# Гейт устойчивости по тест-окнам удалён из кода совсем 2026-08-13 (до того был снят с
# автозапуска вместе с ключом --walkforward, причины в блоке выше).
[ "$OPEN_HOLDOUT" = 1 ] && POSTRUN_ARGV+=(--open-holdout)
# Набор порогов из конфига: по П-8 он один для всех сравниваемых прогонов, поэтому
# отличный от ensemble передаётся с предупреждением, а не молча.
if [ -n "$GATES_CFG" ] && [ "$GATES_CFG" != ensemble ]; then
  log "ВНИМАНИЕ: П-8: набор порогов стадии 2 '$GATES_CFG' из конфига вместо ensemble"
  POSTRUN_ARGV+=(--gates "$GATES_CFG")
fi
# Вырез уходит и в постобработку: стадия 2 обязана собрать окно допуска из тех же дыр,
# которых не видела эволюция. Без этой пары ключей она посчитала бы гейты на прежнем
# окне 2023-2024, то есть на барах, которые эволюция как раз видела.
if [ -n "$FIT_EXCLUDE" ]; then
  POSTRUN_ARGV+=(--fit-exclude "$FIT_EXCLUDE" --fit-exclude-embargo "$FIT_EXCLUDE_EMBARGO")
fi

if [ "$DRY" = 1 ]; then
  printf '[dry-run] contract:'; printf ' %q' "${BUILD_CMD[@]}"; printf '\n'
  echo "[dry-run] redis: порт $PORT, runtime $RUNTIME, dbfilename $NAME.rdb"
  printf '[dry-run] evolution:'; printf ' %q' env "${RUN_ENV[@]}" "${RUN_ARGV[@]}"
  printf ' >> %q 2>&1 &\n' "$RUN_LOG"
  if [ "$NO_POSTRUN" = 1 ]; then
    echo "[dry-run] postrun: пропущена (--no-postrun)"
  else
    printf '[dry-run] postrun:'; printf ' %q' "${POSTRUN_ARGV[@]}"; printf '\n'
  fi
  exit 0
fi

# --- перезапуск внутри detached tmux-сессии ----------------------------------------
# Проверка аргументов уже прошла выше, поэтому кривой ключ падает в терминале
# пользователя, а не молча внутри сессии.
if [ "$USE_TMUX" = 1 ] && [ -z "${ALPHA_RUN_IN_TMUX:-}" ]; then
  preflight
  TMUX_BIN="$(command -v tmux 2>/dev/null || true)"
  if [ -z "$TMUX_BIN" ] && [ -x "$HOME/miniforge3/bin/tmux" ]; then
    TMUX_BIN="$HOME/miniforge3/bin/tmux"
  fi
  LAUNCH_LOG="experiments/logs/${NAME}_launch.log"
  # Сессия tmux наследует окружение tmux-СЕРВЕРА, а не этой оболочки: на общей учётке
  # сервер живёт неделями и подсовывает чужие ALPHA_PROFILER / прокси, а свежий export
  # из терминала внутрь не доходит (09.09.2026, exp_907/908: py-spy на каждом воркере,
  # ALPHA_B2_TOPK не дошёл, паспорт записал 10/1). Поэтому всё, что прогон обязан
  # получить именно из ЭТОЙ оболочки, передаётся внутрь по значению, включая пустой
  # ALPHA_PROFILER: пусто снаружи означает «без профайлера», что бы ни лежало в сервере.
  INNER_ENV="ALPHA_PROFILER=$(printf '%q' "${ALPHA_PROFILER:-}")"
  INNER_ENV="$INNER_ENV ALPHA_B2_TOPK=$(printf '%q' "${ALPHA_B2_TOPK:-10}")"
  INNER_ENV="$INNER_ENV ALPHA_B2_NDROP=$(printf '%q' "${ALPHA_B2_NDROP:-1}")"
  for v in ALL_PROXY ALPHA_REDIS_SERVER ALPHA_PYTHON TMPDIR; do
    if [ -n "${!v:-}" ]; then INNER_ENV="$INNER_ENV $v=$(printf '%q' "${!v}")"; fi
  done
  INNER="cd $(printf '%q' "$B") && env $INNER_ENV ALPHA_CPU_BOUND= ALPHA_RUN_IN_TMUX=1 bash scripts/run_alpha.sh"
  INNER="$INNER $(printf '%q ' "${FINAL_ARGS[@]}")2>&1 | tee $(printf '%q' "$LAUNCH_LOG")"
  if [ -z "$TMUX_BIN" ]; then
    die "tmux не найден ни в PATH, ни в $HOME/miniforge3/bin/tmux. Поставьте tmux и запустите: tmux new-session -d -s alpha_$NAME '$INNER'"
  fi
  # Session-specific variables avoid stale credentials in a long-lived tmux server.
  # Custom factories declare additional environment names, never values, here.
  TMUX_ENV=()
  for v in NABLA_MODEL_REGISTRY NABLA_TRIAL_BUDGET "${ALPHA_LLM_API_KEY_ENV:-OPENAI_API_KEY}" HTTPS_PROXY HTTP_PROXY \
      ALPHA_LLM_FACTORY ALPHA_LLM_TRANSPORT ALPHA_LLM_BASE_URL ALPHA_LLM_API_KEY_ENV ${ALPHA_LLM_ENV_NAMES:-}; do
    TMUX_ENV+=(-e "$v=${!v:-}")
  done
  "$TMUX_BIN" new-session ${TMUX_ENV[@]+"${TMUX_ENV[@]}"} -d -s "alpha_$NAME" "$INNER" || die "tmux new-session не удался"
  log "сессия alpha_$NAME запущена"
  log "лог:      $LAUNCH_LOG"
  log "смотреть: tail -f $LAUNCH_LOG"
  log "войти:    tmux attach -t alpha_$NAME"
  exit 0
fi

# --- тело прогона (терминал или tmux) --------------------------------------------------
preflight
# Publish the effective grid once. Resume reads the immutable run copy, never refits.
PYTHONPATH=src "$PYBIN" - "$GRID_MODE" "$GRID_LIMITS" "$RUNTIME" "$EXP_DIR" "$RESUME" <<'PY' || die "сетка не подготовлена; см. docs/grid.md"
import json,sys
from pathlib import Path
from foundation.seed_grid import fixed_grid,save_grid
mode,limits,runtime,experiment,resume=sys.argv[1:]
limits=json.loads(limits);dest=Path(experiment)/'grid.json'
if resume=='1':
    grid=json.loads(dest.read_text())
    if grid['mode']!=mode or grid['limits']!=limits:
        raise ValueError('resume changes grid mode/limits; use the original settings')
else:
    grid=json.loads((Path(runtime)/'grid.json').read_text()) if mode=='seeds' else fixed_grid(limits)
    save_grid(dest,grid)
print(f"frozen grid: {grid['resolutions']}, mode={mode}; {dest}")
PY
export ALPHA_BEHAVIOR_KNOTS="$B/$EXP_DIR/grid.json"
export ALPHA_ARCHIVE_GRID=$("$PYBIN" -c 'import json,sys; print(json.dumps(json.load(open(sys.argv[1]))["resolutions"]))' "$EXP_DIR/grid.json")
export ALPHA_MAP_RESOLUTIONS=$("$PYBIN" -c 'import json,sys; print(",".join(map(str,json.load(open(sys.argv[1]))["resolutions"])))' "$EXP_DIR/grid.json")
GRID_SIZE=$("$PYBIN" -c 'import json,math,sys; print(math.prod(json.load(open(sys.argv[1]))["resolutions"]))' "$EXP_DIR/grid.json")
for i in "${!RUN_ARGV[@]}"; do
  case "${RUN_ARGV[$i]}" in
    behavior_space.resolutions=*) RUN_ARGV[$i]="behavior_space.resolutions=$ALPHA_ARCHIVE_GRID" ;;
    island_max_size=*) RUN_ARGV[$i]="island_max_size=$((GRID_SIZE * CELL_CAPACITY))" ;;
  esac
done
RUN_ENV+=("ALPHA_BEHAVIOR_KNOTS=$ALPHA_BEHAVIOR_KNOTS" "ALPHA_ARCHIVE_GRID=$ALPHA_ARCHIVE_GRID" "ALPHA_MAP_RESOLUTIONS=$ALPHA_MAP_RESOLUTIONS")
log "===== $NAME: objective=$FIT на книге $FITBOOK, seeds=$SEEDS, model=$MODEL, epochs=$EPOCHS, candidates=$CANDIDATES, parallel=$PARALLEL, dags=$DAGS ====="
log "окружение прогона: ALPHA_B2_TOPK=${ALPHA_B2_TOPK:-10} ALPHA_B2_NDROP=${ALPHA_B2_NDROP:-1} профайлер=${ALPHA_PROFILER:+задан} ALL_PROXY=${ALL_PROXY:+задан}"
for v in HTTPS_PROXY HTTP_PROXY; do
  if [ -n "${!v:-}" ]; then
    # httpx для https:// берёт HTTPS_PROXY раньше ALL_PROXY: туннель будет обойдён
    log "$v задан; значение скрыто"
  fi
done

# Продолжение прогона пересобирает контракт, поэтому сверяем его с тем, под которым
# считался архив.
# Иначе --resume с другим --objective или --seeds молча подменил бы задачу под уже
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
  log "продолжение: контракт совпадает с прошлым (objective=$FIT на книге $FITBOOK, seeds=$SEEDS)"
fi

# Вырез в контракт не входит (он живёт в окружении), поэтому --resume с другим вырезом
# прошёл бы предыдущую сверку и дописал бы в архив кандидатов, оценённых на ДРУГИХ барах.
# Сверяем с паспортом отдельно.
if [ "$RESUME" = 1 ] && [ -f "$EXP_DIR/run_meta.json" ]; then
  "$PYBIN" - "$EXP_DIR/run_meta.json" "$FIT_EXCLUDE" "$FIT_EXCLUDE_EMBARGO" <<'PY' || die "--resume меняет вырез окон"
import json, sys
meta = json.load(open(sys.argv[1]))
was = meta.get("fit_exclude") or {}
was_spec, want_spec = (was.get("spec") or ""), sys.argv[2]
was_emb, want_emb = str(was.get("embargo_bars", 0)), sys.argv[3]
bad = [(k, a, b) for k, a, b in (("spec", was_spec, want_spec),
                                 ("embargo_bars", was_emb, want_emb)) if a != b]
for key, a, b in bad:
    print(f"FATAL: --resume меняет fit_exclude.{key}: архив считался при {a!r}, "
          f"запрошено {b!r}", file=sys.stderr)
sys.exit(1 if bad else 0)
PY
fi

if [ "$RESUME" = 1 ] && [ -f "$EXP_DIR/run_meta.json" ]; then
  env "${RUN_ENV[@]}" "$PYBIN" scripts/check_resume.py --meta "$EXP_DIR/run_meta.json" \
    --panel-dir "$PANEL_DIR" --seeds "$SEEDS" || die "параметры/данные продолжения изменились"
fi

log "контракт: $CONTRACT"
"${BUILD_CMD[@]}" || die "сборка контракта не удалась"
if [ -n "$PROMPT_PACK" ]; then
  "$PYBIN" scripts/evolution_prompt_builder.py bind --config "$CONFIG_ARG" --pack "$PROMPT_PACK" --expect "$PACK_ID" --contract "$CONTRACT" --dest "$B/$EXP_DIR/prompt_pack" || die "failed to freeze prompt pack"
fi
if [ "$FIT" = custom ]; then
  export ALPHA_OBJECTIVE_FILE="$CONTRACT/custom_objective.py"
  RUN_ENV+=("ALPHA_OBJECTIVE_FILE=$ALPHA_OBJECTIVE_FILE")
fi

# Папка эксперимента заводится СРАЗУ, до первой мутации, и в ней лежит паспорт прогона.
# Раньше experiments/exp_N появлялась только на постобработке, то есть по ходу прогона
# не было ни одного места, где видно, чем этот номер занят и с какими параметрами
# считается. Паспорт пишется до запуска, значит его нельзя подогнать под результат.
mkdir -p "$EXP_DIR"
PYTHONPATH=src "$PYBIN" - "$EXP_DIR/environment.json" <<'PY' || die "не удалось сохранить версии окружения"
import sys
from alpha_runtime.reproducibility import environment,write_json
write_json(sys.argv[1],environment('.'))
PY
# Копия конфига прогона рядом с паспортом: по ней прогон повторяется той же командой.
if [ -n "$CONFIG_ARG" ]; then
  cp "$CONFIG_ARG" "$EXP_DIR/run_config.yaml" || die "не смог скопировать конфиг в $EXP_DIR"
  export ALPHA_RUN_CONFIG="$EXP_DIR/run_config.yaml"
fi
# Immutable initial pool and strategy settings for baseline plots and replay.
if [ ! -d "$EXP_DIR/initial_seeds" ]; then
  mkdir -p "$EXP_DIR/initial_seeds"
  cp "src/seed_pools/$SEEDS/"*.py "$EXP_DIR/initial_seeds/" || die "не удалось сохранить стартовые сиды"
fi
PYTHONPATH=src "$PYBIN" - "${ALPHA_STRATEGY_CONFIG:-configs/variants/finale.yaml}" "$EXP_DIR/finale_config.yaml" "$PORTFOLIO_WEIGHTING" <<'PY' || die "не удалось сохранить параметры итогового портфеля"
import sys
from foundation.strategy_config import freeze_strategy
freeze_strategy(*sys.argv[1:])
PY
PYTHONPATH=src "$PYBIN" - "$EXP_DIR/run_meta.json" <<PY || die "не смог записать паспорт прогона"
import json, os, sys, time, pathlib
sys.path.insert(0, "scripts")
from panel_fingerprint import run_stamp
import alpha_factors.validate as v
import foundation.universe as u

def _init_block():
    mode = os.environ.get("ALPHA_INIT_MODE", "scratch")
    blk = {"mode": mode}
    if mode == "warm_start":
        import hashlib as _h
        idx = pathlib.Path("src/seed_pools") / "$SEEDS" / "index.json"
        prov = json.loads(idx.read_text()).get("provenance", {}) if idx.exists() else {}
        blk.update(parent_exp=int(os.environ["ALPHA_INIT_FROM"]),
                   by=os.environ.get("ALPHA_INIT_BY"), top=int(os.environ.get("ALPHA_INIT_TOP", "0")),
                   pool="$SEEDS", n_seeds=len(prov.get("chosen") or []),
                   parent_programs_stored=prov.get("parent_programs_stored"),
                   selection_saw=prov.get("selection_saw"),
                   pool_index_sha256=_h.sha256(idx.read_bytes()).hexdigest() if idx.exists() else None)
    return blk

root = pathlib.Path(".").resolve()
stamp = run_stamp(root, "$PANEL_DIR")

# Вырез окон (В-1): строка, эмбарго, разобранные окна и отпечаток манифеста-источника.
spec = "$FIT_EXCLUDE".strip()
manifest_path = "$FIT_EXCLUDE_SRC".strip()
if spec:
    import hashlib
    from foundation.splits import parse_exclude_windows
    windows = parse_exclude_windows(spec)
    cutout = {
        "spec": spec,
        "embargo_bars": int("$FIT_EXCLUDE_EMBARGO"),
        "n_windows": len(windows),
        "windows": [[str(lo.date()), str(hi.date())] for lo, hi in windows],
        "manifest": manifest_path or None,
        "manifest_sha256": (hashlib.sha256(pathlib.Path(manifest_path).read_bytes()).hexdigest()
                            if manifest_path and pathlib.Path(manifest_path).exists() else None),
    }
else:
    cutout = None

# Правый край окна обучения: то, что реально увидит build_context. Пишется всегда, потому
# что отклонение от П-7 обязано быть видно в паспорте, а не только в строке запуска.
import alpha_factors.context as ctx
fitness_end = os.environ.get("ALPHA_FITNESS_END", ctx.FITNESS_END)

from alpha_runtime.cell_archive import policy as cell_policy
meta = {
    "cell_archive": cell_policy(),
    "name": "$NAME", "exp_id": $EXP_ID, "fitness": "$FIT", "fitness_book": "$FITBOOK",
    "contour": "$CONTOUR", "panel_dir": "$PANEL_DIR",
    "seed_pool": "$SEEDS",
    "portfolio_oos": bool($PORTFOLIO_OOS),
    **({"portfolio_every_epochs": int("$PORTFOLIO_EVERY")} if "$PORTFOLIO_EVERY" else {}),
    "model": "$MODEL", "epochs": $EPOCHS, "candidates_per_generation": $CANDIDATES,
    "max_in_flight": $PARALLEL, "max_concurrent_dags": $DAGS,
    "cpu_limit": int("$CPUS") if "$CPUS" else None,
    "launch_mode": "tmux" if os.environ.get("ALPHA_RUN_IN_TMUX") else "foreground",
    "redis_port": $PORT, "redis_runtime": "$RUNTIME", "contract_dir": "$CONTRACT",
    "algorithm": "factor_3d_roles_wide", "pipeline": "with_context_prefix",
    "market_provider": "imoex", "target_mode": "market", "book": "long",
    "resume": bool($RESUME), "open_holdout": bool($OPEN_HOLDOUT),
    "random_seed": $RANDOM_SEED, "checkpoint_seconds": $CHECKPOINT_SECONDS,
    "grid": stamp["evaluation_contract"]["grid"],
    # Происхождение стартового пула: scratch (готовый пул), resume (продолжение номера),
    # warm_start (дообучение от альф прошлого прогона, --init-from).
    "init": _init_block(),
    "started_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    "run_log": "$RUN_LOG",
    # Вырез окон (В-1). Без этого блока прогон с вырезом задним числом неотличим от
    # прогона без выреза: сами окна нигде больше не сохраняются, а отпечаток панели
    # снимается с файлов parquet, то есть ДО выреза.
    "fit_exclude": cutout, "fitness_end": fitness_end,
    # Привязка прогона к состоянию данных и кода. Панель лежит вне git, поэтому без
    # отпечатка её файлов номер эксперимента задним числом не связать с тем срезом, на
    # котором считался архив.
    "repo": stamp["repo"],
    "panel": stamp["panel"],
    "evaluation_contract": stamp["evaluation_contract"],
    # Вселенная и капитал книги входят в оценку через потолок веса по обороту
    # (П-23, пункт 2): недоразмещённое остаётся деньгами без ставки, поэтому величина
    # капитала двигает F1 и F5. Без записи в паспорт прогон задним числом не связать с той
    # вселенной, на которой считался архив.
    "constants": {"ALPHA_TURNOVER_PENALTY": v.TURNOVER_PENALTY,
                  "ALPHA_MARTIN_LAMBDA_D": v.MARTIN_LAMBDA_D,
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
    "turnover_penalty_declared": bool(os.environ.get("ALPHA_TURNOVER_PENALTY_DECLARED")),
    "panel_extra_prefix": os.environ.get("ALPHA_PANEL_EXTRA_PREFIX", ""),
    # Конфиг прогона (--config): копия лежит рядом, None = прогон запущен ключами
    "run_config": os.environ.get("ALPHA_RUN_CONFIG") or None,
    "runtime_env": {k: val for k, val in os.environ.items() if k in {
        "ALPHA_TRAIN_END", "ALPHA_VAL_START", "ALPHA_VAL_END", "ALPHA_TEST_START", "ALPHA_TEST_END",
        "ALPHA_CELL_CAPACITY", "ALPHA_CELL_MAX_CORR",
        "ALPHA_SIM_START", "ALPHA_ARCHIVE_GRID", "ALPHA_MAP_RESOLUTIONS", "ALPHA_DAG_TIMEOUT",
        "ALPHA_RANDOM_SEED", "ALPHA_BEHAVIOR_KNOTS",
        "ALPHA_TRADE_SATURDAY", "ALPHA_TRADE_SUNDAY", "ALPHA_SUNDAY_METRICS",
        "ALPHA_EVALUATION_COSTS", "ALPHA_REPORT_COSTS", "ALPHA_OBJECTIVE_FILE",
        "ALPHA_PANEL_EXTRA_PREFIX", "ALPHA_EVAL_RESAMPLE", "ALPHA_EVAL_LAG", "ALPHA_ANNUAL_BARS",
        "ALPHA_B2_TOPK", "ALPHA_B2_NDROP", "ALPHA_B2_CAP", "ALPHA_B2_MAX_PASSES", "ALPHA_B2_TOL", "ALPHA_B2_MIN_BETA_BARS",
        "ALPHA_LLM_FACTORY", "ALPHA_LLM_TRANSPORT", "ALPHA_LLM_BASE_URL", "ALPHA_LLM_TEMPERATURE", "ALPHA_LLM_MAX_TOKENS", "ALPHA_LLM_TIMEOUT"}},
}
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
  if "$PYBIN" -c "import redis; redis.Redis(port=$P, socket_connect_timeout=3, socket_timeout=3, retry=redis.retry.Retry(redis.backoff.NoBackoff(), 0)).ping()" 2>/dev/null; then
    log "redis :$P уже отвечает"; return 0
  fi
  rm -f "$D/redis.pid"
  nohup "$RS" "$D/redis.conf" >> "$D/redis_stdout.log" 2>&1 &
  local i
  for i in $(seq 1 24); do
    sleep 3
    "$PYBIN" -c "import redis; redis.Redis(port=$P, socket_connect_timeout=3, socket_timeout=3, retry=redis.retry.Retry(redis.backoff.NoBackoff(), 0)).ping()" 2>/dev/null \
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
write_redis_conf "$PORT"  # apply the requested checkpoint interval also on resume
start_redis "$PORT" "$RUNTIME" || die "redis :$PORT не поднялся"
"$PYBIN" - "$PORT" "$CHECKPOINT_SECONDS" <<'PY' || die "не удалось настроить период контрольных точек"
import sys, redis
redis.Redis(port=int(sys.argv[1]), socket_timeout=5).config_set('save', f'{sys.argv[2]} 1')
PY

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
rm -f "$RUNTIME/STOP_REQUESTED"
echo "$$" > "experiments/logs/${NAME}_launcher.pid"
trap 'rm -f "experiments/logs/${NAME}_launcher.pid" "experiments/logs/${NAME}_run.pid"' EXIT
env "${RUN_ENV[@]}" "${RUN_ARGV[@]}" >> "$RUN_LOG" 2>&1 &
PID=$!
echo "$PID" > "experiments/logs/${NAME}_run.pid"
log "PID $PID (redis :$PORT), жду завершения"

PORTFOLIO_PID=""; PORTFOLIO_RC=0
if [ -n "$PORTFOLIO_EVERY" ]; then
  env "${RUN_ENV[@]}" "PYTHONPATH=src:$CONTRACT" "ALPHA_HELPER_DIR=$CONTRACT" ALPHA_STAGE2_BOOK=topk \
    "$PYBIN" scripts/portfolio_epochs.py --exp "$EXP_ID" --gates "${GATES_CFG:-ensemble}" --engine-pid "$PID" \
    >> "$EXP_DIR/portfolio_epochs.log" 2>&1 &
  PORTFOLIO_PID=$!
fi

# Папка эксперимента обновляется ПО ХОДУ прогона: раз в REFRESH_SEC живой архив redis
# выкладывается в experiments/exp_N/all_elites вместе с SUMMARY.md, где видно число
# сохранённых программ, валидных факторов, лучшая оценка и покрытие ниш. Снимок только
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
# Ctrl-C/HUP/TERM forward to the engine; finish its archive export and checkpoint.
INTERRUPTED=0
stop_engine(){
  INTERRUPTED=1
  log "остановка: SIGTERM эволюции; жду сохранения архива"
  kill -TERM "$PID" 2>/dev/null || true
}
trap stop_engine INT TERM HUP
wait "$PID"; RUN_RC=$?
[ ! -f "$RUNTIME/STOP_REQUESTED" ] || INTERRUPTED=1
if [ "$INTERRUPTED" = 1 ]; then
  wait "$PID"; RUN_RC=$?
  NO_POSTRUN=1
fi
trap - INT TERM HUP
kill "$REFRESHER" 2>/dev/null || true
if [ -n "$PORTFOLIO_PID" ]; then
  wait "$PORTFOLIO_PID" || PORTFOLIO_RC=$?
  [ "$PORTFOLIO_RC" = 0 ] || log "Ошибка промежуточного портфеля: $EXP_DIR/portfolio_epochs.log"
fi
if [ "$RUN_RC" = 0 ]; then
  log "эволюция завершена штатно"
else
  log "эволюция завершилась с кодом $RUN_RC, постобработку всё равно запускаю (архив уже есть)"
  [ "$RUN_RC" != 137 ] || log "код 137: процесс убит извне, возможна нехватка RAM; уменьшите --dags/--parallel, проверьте системный журнал"
fi

# Final disk export must include the last completed generation, even with --no-postrun.
EXPORT_RC=0
env "${RUN_ENV[@]}" ALPHA_REDIS_HOST=127.0.0.1 "ALPHA_REDIS_PORT=$PORT" \
    "$PYBIN" scripts/build_experiment.py --exp "$EXP_ID" --redis-db 0 --prefix alpha_factors \
    >> "$EXP_DIR/refresh.log" 2>&1 || EXPORT_RC=$?

# Снимок сразу после эволюции, до постобработки: она читает архив, но не пишет его, а
# держать несколько гигабайт единственной копией в памяти на всё время stage2/stage3 нет
# причины. Периодические save в redis.conf покрывают падение по ходу прогона, этот вызов
# фиксирует финальное состояние.
log "снимок архива на диск"
SNAP_OK=1
"$PYBIN" - "$PORT" "$RUNTIME" <<'PY' || { SNAP_OK=0; log "снимок не удался (архив остаётся в памяти redis)"; }
import pathlib, sys, time, redis
port, runtime = int(sys.argv[1]), pathlib.Path(sys.argv[2])
r = redis.Redis(host="127.0.0.1", port=port, socket_connect_timeout=5, socket_timeout=900)
# Периодический снимок мог начаться за секунды до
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
sys.path.insert(0,'src')
from alpha_runtime.reproducibility import checkpoint_record
checkpoint_record(runtime, pathlib.Path('experiments') / ('exp_' + runtime.name.removeprefix('.redis_runtime_exp')))
PY

if [ "$NO_POSTRUN" = 1 ]; then
  log "постобработка пропущена (--no-postrun): архив в redis :$PORT и в $EXP_DIR/all_elites"
  POST_RC=0
else
  log "постобработка: ${POSTRUN_ARGV[*]}"
  "${POSTRUN_ARGV[@]}"; POST_RC=$?
fi

# Redis гасится после постобработки (она читает живой архив), когда снимок на диске точно
# есть. Раньше архив жил в памяти, пока кто-нибудь не вспомнил про stop_alpha.sh: на
# сервере два забытых прогона держали 100 ГБ. --resume поднимает .rdb сам (start_redis
# стартует redis-server с dir/dbfilename этого прогона). --no-postrun оставляет redis
# нарочно: кампания розыгрышей читает его своими стадиями. stop_alpha.sh --shutdown отсюда
# не зовётся: он убивает tmux-сессию, то есть этот же процесс.
if [ "$NO_POSTRUN" != 1 ] && [ "$KEEP_REDIS" != 1 ] && [ "$SNAP_OK" = 1 ]; then
  "$PYBIN" - "$PORT" <<'PY' 2>/dev/null && REDIS_NOTE="redis :$PORT погашен, снимок $RUNTIME/$NAME.rdb" \
    || REDIS_NOTE="redis :$PORT не погас, остановить: scripts/stop_alpha.sh --name $NAME --shutdown"
import sys, redis
r = redis.Redis(host="127.0.0.1", port=int(sys.argv[1]), socket_connect_timeout=5)
try:
    r.shutdown(nosave=True)
except redis.exceptions.ConnectionError:
    pass  # shutdown рвёт соединение, это и есть успех
PY
else
  REDIS_NOTE="redis :$PORT оставлен (остановить: scripts/stop_alpha.sh --name $NAME --shutdown)"
fi

"$PYBIN" - "$EXP_DIR/run_status.json" "$RUN_RC" "$POST_RC" "$EXPORT_RC" "$((1-SNAP_OK))" "${PORTFOLIO_EVERY:+$PORTFOLIO_RC}" <<'PY_STATUS'
import json, sys
from pathlib import Path
status = dict(zip(("evolution_exit_code", "postrun_exit_code", "export_exit_code", "checkpoint_exit_code"), map(int, sys.argv[2:6])))
if sys.argv[6]:
    status["portfolio_epochs_exit_code"] = int(sys.argv[6])
Path(sys.argv[1]).write_text(json.dumps(status, indent=2) + "\n")
PY_STATUS
"$PYBIN" scripts/report_run.py --exp "$EXP_ID" || log "не удалось записать REPORT.md"
log "готово: эксперимент $EXP_DIR, графики $EXP_DIR/plots, контракт $CONTRACT"
log "$REDIS_NOTE"
[ "$RUN_RC" = 0 ] || exit "$RUN_RC"
[ "$EXPORT_RC" = 0 ] || exit "$EXPORT_RC"
[ "$SNAP_OK" = 1 ] || exit 1
[ "$PORTFOLIO_RC" = 0 ] || exit "$PORTFOLIO_RC"
exit "$POST_RC"
