# evolve_alpha

Актуальная версия часовой эволюции соответствует запуску **exp44**. Самые лучшие
текущие наборы находятся в **exp44** (7 альф) и **exp39, эпоха 20** (32 альфы).
[Результаты и пояснения](docs/results/20260917/README.md),
[код альф exp44](selected_alphas/exp44/),
[код альф exp39](selected_alphas/exp39/).
В exp44 добавлены веса по величине сигнала, ребалансировка доступных бумаг при
заморозке отдельных позиций и генерация независимых механизмов.
[Настройки и запуск этой версии](docs/value_evolution/README.md).

Остальная часть README описывает также прежние контуры; их параметры и результаты
следует отличать от опубликованных наборов exp44 и exp39.

Для нового часового контура используйте [инструкцию запуска](docs/fast_hourly.md).
[Два отчёта по exp35](docs/reports/20260910_fast_hourly/README.md) содержат ревизию,
измерение ускорения и сравнение с исходным пулом. Ниже сохранено описание дневного
контура и прежнего эталона exp22; его defaults не заменяют часовой профиль.

Эволюционный поиск альфа-факторов на акциях MOEX. LLM переписывает python-код факторов,
MAP-Elites хранит лучших по нишам поведения, симуляция портфеля считает фитнес. Отобранные
факторы проходят статистические тесты, собираются в комбинацию с равными весами рангов и
один раз проверяются на отложенной выборке 2025+. На выходе библиотека факторов и её
бэктест, готовой торговой стратегии нет.

Python 3.12, Bash, Redis, Linux. Данные: дневные бары MOEX (борд TQBR) с 2013-01 по
2026-06, в репозиторий не входят. Эталонный прогон: `experiments/exp_22` (фитнес `f2_ic`,
100 эпох); его настройки служат значениями по умолчанию для всех команд ниже. Каждая
мутация это платный запрос к модели через OpenRouter.

## Быстрый старт

```bash
# 1. Эволюция на свободном номере exp30, идёт часами. Ключи выписаны явно
#    и равны настройкам эксперимента 22: фитнес ic (= f2_ic, средний дневной
#    RankIC) на книге b1, 100 эпох по 40 кандидатов, 25 мутаций в работе,
#    12 параллельных графов, пул из 448 стартовых факторов.
scripts/run_alpha.sh --name exp30 --fitness ic --fitness-book b1 \
    --epochs 100 --candidates 40 --parallel 25 --dags 12 \
    --seeds alpha_448 --model google/gemini-3.1-flash-lite

# 2. Бэктест бета-нейтрального портфеля: книга b2, top k=3 (по три бумаги
#    в лонг и в шорт), n_drop=2 (не больше двух замен за день с каждой
#    стороны), комбинация отобранных факторов exp_22, панель с барами
#    до 07.2026, все пять окон.
PYTHONPATH=src .venv/bin/python scripts/backtest.py --exp 22 --book b2 \
    --k 3 --n-drop 2 --factors experiments/exp_22/selected \
    --panel data/panel_holdout_202603_202607

# 3. Результаты: таблица метрик по окнам и графики против бенчмарков.
cat experiments/exp_22/backtest/b2/metrics.csv
ls  experiments/exp_22/backtest/b2/fig_equity_*.pdf
```

Обе команды повторяют значения по умолчанию, поэтому пропущенный ключ ничего не меняет:
`scripts/run_alpha.sh --name exp30` и `scripts/backtest.py` без ключей дают те же прогоны.
Проверка контура перед долгим прогоном: `scripts/run_alpha.sh --name exp31 --epochs 3
--candidates 8`: три эпохи по восемь кандидатов проходят за минуты и стоят копейки.

## Как устроено

```mermaid
%%{init: {"flowchart": {"padding": 34, "wrappingWidth": 420, "nodeSpacing": 70, "rankSpacing": 55}}}%%
flowchart TD
    P["build_panel.py, панель данных"] -->|data/panel| B["run_alpha.sh, эволюция"]
    B -->|redis| X["build_experiment.py, архив"]
    B -->|redis| F["plot_*.py, графики эволюции"]
    X -->|all_elites/| C["run_stage2.py, гейты отбора"]
    C -->|stage2_report.json| D["run_stage3.py, комбинация"]
    C -->|stage2_report.json| S["export_selected.py, отобранные факторы"]
    S -->|selected/| E["backtest.py, книга b2"]
```

Подпись стрелки это артефакт, который шаг отдаёт следующему. `export_selected.py` выкладывает
в `selected/` все факторы, прошедшие гейты: код, метрики, предков. Бэктест торгует их
комбинацию книгой b2 (k=3, n_drop=2). `run_stage3.py` собирает свою комбинацию в
`champion/`, и на этом его ветка кончается.

Кандидат это детерминированная функция `entrypoint(panel) -> factor[begin, secid]` без
обучаемых параметров, ранжирование кросс-секционное на каждом баре. Конвейер загружает пул
альфа-факторов (Alpha101/158/191) как стартовое поколение, в цикле отбирает родителей из
архива, просит LLM переписать их код и оценивает каждого кандидата одним проходом книги.
Всю цепочку после эволюции запускает `scripts/postrun_alpha.sh`, гейты работают на выборке,
которая в эволюции не участвовала. Панель данных читают все шаги через
`src/foundation/panel_loader.py`, на схеме эта стрелка показана один раз. Отложенная выборка
2025+ вскрывается один раз на номер эксперимента, запрет действует на уровне загрузчика
данных.

## Установка

### С нуля (свежий клон, любая машина)

Точный срез окружения лежит в `requirements.lock.txt` (pip freeze от 2026-08-13,
python 3.12.13). Бэктест воспроизводится побитово только на этих версиях:
критичны `python 3.12.x`, `numpy 2.5.1` и `pandas 2.2.2`, остальное влияет
на эволюцию и графики, но не на числа портфеля.

```bash
# 1. интерпретатор и venv (uv ставит CPython 3.12 сам)
uv venv .venv --python 3.12

# 2. все зависимости точно по срезу; строка "-e ./src/gigaevo_core"
#    внутри lock-файла ставит движок эволюции editable из этого же репо
uv pip install -r requirements.lock.txt

# 3. проверка версий, от которых зависит побитовое совпадение
.venv/bin/python -c "import sys,numpy,pandas; print(sys.version.split()[0], numpy.__version__, pandas.__version__)"
# ожидается: 3.12.x 2.5.1 2.2.2
```

Пакеты `bottleneck` и `numexpr` ставить нельзя: pandas при их наличии молча
переключает на них float-операции, меняется порядок суммирования, значения
факторов уплывают в последнем бите, и на днях, где кандидаты в top-k почти
равны, состав книги расходится с эталоном. Замер 2026-08-13: с bottleneck
2 фактора из 20 уже отличаются на ~1e-15. `make env` проверяет их отсутствие.

Redis нужен только эволюции (`run_alpha.sh`), бэктесту нет; на новой машине
поставить `redis-server` любым способом (пакетный менеджер или conda).

Ещё два условия точного воспроизведения бэктеста exp_22 (полный список в
`launch_instructions.pdf`, раздел «Требования и установка окружения»):
снимок контракта `src/alpha_factors_run/exp22` должен лежать в клоне (его
`helper.py` импортируют факторы, и он отличается от `src/alpha_factors/helper.py`);
для честного пересчёта задать `--out` в пустой каталог, потому что в git лежит
готовый `experiments/exp_22/backtest/composite_fit.parquet` и скрипт молча
читает его вместо расчёта. Файл из git при этом служит эталоном: свежий
композит обязан совпасть с ним побитово, контрольные числа окна w202601
(книга b2, k=3, n_drop=2): PnL +14.54%, MDD 20.43%. Побитово сверять только
прогоны с одинаковым набором `--windows`: запуск одного окна val грузит панель
без партиции test (уже колонок), и последний бит колонки net отличается от
прогона всех пяти окон; метрики и пути equity совпадают.

### На этой машине (как есть сейчас)

`.venv` это символьная ссылка на `../evolve_strategies/gigaevo_env`, пакет `gigaevo`
установлен из `src/gigaevo_core` в режиме editable. Redis берётся из того же
соседнего окружения. Проверка всего разом: `make env`; по частям:

```bash
.venv/bin/python --version                            # 3.12.x
ls ../evolve_strategies/gigaevo_env/bin/redis-server  # redis
tmux -V                                               # или ~/miniforge3/bin/tmux
grep -c OPENAI_API_KEY .env                           # ключ OpenRouter
ls -lh data/panel/                                    # train/val/test.parquet
```

## Запуск эволюции

Единственная точка входа: `scripts/run_alpha.sh`. Скрипт собирает контракт задачи,
поднимает отдельный Redis, запускает эволюцию в detached-сессии tmux (разрыв SSH прогон
не прерывает) и после эволюции сам вызывает постобработку. Значения по умолчанию повторяют
exp_22, обязателен только `--name`; в терминале недостающие ключи спрашиваются в диалоге,
из скрипта или cron молча берутся дефолты.

```text
--name expN|N       номер прогона, каталог experiments/exp_N        (обязателен)
--fitness M         фитнес-функция                                  (ic = f2_ic)
--fitness-book B    книга фитнеса, меняет только f1 и f5            (b1)
--epochs N          поколений эволюции                              (100)
--candidates N      кандидатов за поколение                         (40)
--parallel N        мутаций одновременно в работе                   (25)
--dags N            параллельных вычислительных графов              (12; 24 на часовом)
--seeds POOL        пул стартовых альфа-факторов        (alpha_448; часовой alpha_448_hourly)
--model ID          модель OpenRouter для мутаций                   (google/gemini-3.1-flash-lite)
--contour C         контур данных: daily или intraday_hour          (daily)
--open-holdout      однократное вскрытие выборки 2025+              (закрыта)
--resume            продолжить прерванный прогон
--dry-run           напечатать план и выйти
```

Пять фитнес-функций (все за вычетом штрафа за оборот сигнала; набор читается из
`src/alpha_factors/validate.py`):

1. `f1_net_pnl` (`pnl`, `f1`): итоговая доходность книги на обучении. Поощряет максимум
   заработка без учёта риска.
2. `f2_ic` (`ic`, `f2`): средняя дневная ранговая корреляция баллов с очищенной от рынка
   доходностью через бар (решение в день t, сделка по закрытию t+1, зарабатывается бар
   t+2), x100.
3. `f3_icir` (`icir`, `f3`): тот же IC, делённый на его разброс по дням. Поощряет
   стабильное ранжирование.
4. `f4_ricir` (`ricir`, `f4`): ICIR со свежестью, вес наблюдения падает вдвое за 252
   торговых дня.
5. `f5_martin` (`martin`, `f5`): Martin ratio (доходность к Ulcer-индексу) вклада отбора:
   из дневной доходности книги вычтена рыночная часть, среднее по блокам в 126 баров с
   весом свежести минус 1.5 x их разброс. Поощряет плавный рост без длинных просадок.

Портфель бэктеста k=3 / n_drop=2 в запуск эволюции не входит намеренно: `ALPHA_TK_TOPK` /
`ALPHA_TK_NDROP` в окружении эволюции изменили бы карту метрик каждого кандидата и сломали
бы сопоставимость с exp_22, чей фитнес считался на книге k=10 / n_drop=1.

```bash
tail -f experiments/logs/exp30_launch.log       # ход прогона по шагам
tail -f experiments/logs/exp30_run.log          # подробный лог эволюции
tmux attach -t alpha_exp30                      # войти в сессию, выход Ctrl-b d
scripts/stop_alpha.sh --name exp30 --shutdown   # остановить и погасить Redis
scripts/run_alpha.sh --name exp30 --resume      # продолжить с того же места
```

`tmux kill-session` не использовать: процесс эволюции не обрабатывает SIGHUP и завершается
на середине шага. `stop_alpha.sh` шлёт SIGTERM и снимает снимок Redis. При продолжении
контракт сверяется с прошлой сборкой: смена `--fitness`, `--seeds` или `--fitness-book`
отклоняется, число эпох и модель менять можно.

Постобработка (`scripts/postrun_alpha.sh`) идёт автоматически и наполняет
`experiments/exp_N/`: `SUMMARY.md` и `all_elites/` (весь архив с кодом и метриками),
`stage2_report.{json,md}` (гейты на невиданном окне 2023-2024), `selected/` (досье
допущенных факторов с предками), `champion/` (комбинация и её бэктест),
`plots/` (эволюция, метрики по эпохам, кривые роста), `backtest/` (книга k=3/n=2).
Скрипт идемпотентен: если графики на месте, повторный вызов ничего не пересчитывает.

### Контур intraday_hour (часовые бары)

Второй контур запуска: те же имена, та же эволюция и тот же отбор, но панель часовая и
исполнение по открытиям. Сигнал считается по закрытию часа h, исполняется по открытию
часа h+1 (комиссия 3 б.п. за сторону, как в дневном контуре), результат берётся по
открытию часа h+2 (внутри дня это закрытие h+1 без разрыва). Технически это кодируется
в самой панели: `ret` = total-return открытие-к-открытию, и обычная механика симуляторов
(сдвиг балла на бар, первый заработанный бар t+2) даёт ровно этот тайминг.

```bash
# 1. собрать часовую панель data/panel_hourly/{train,val,test}.parquet
#    из data/raw/ohlcv_hourly.parquet (основная сессия 09-18, единицы уже
#    непрерывные, дивиденды дневной панели делятся на последний сплит-фактор
#    и ложатся в первый бар экс-дня); правый край = покрытие дневных дивидендов
.venv/bin/python scripts/build_panel_hourly.py

# 2. запуск эволюции: все ключи равны дефолтам exp_22, добавлен только контур;
#    --contour intraday_hour выставляет ALPHA_PANEL_DIR=data/panel_hourly,
#    ALPHA_EVAL_RESAMPLE=1h, ALPHA_EVAL_LAG=decide_t_trade_t1_open,
#    ALPHA_ANNUAL_BARS=2458 (часовых баров в год на FIT-спане),
#    ALPHA_B2_TOPK=3, ALPHA_B2_NDROP=2 (книга B2 контура) и
#    GIGAEVO_MAX_OUTPUT_SIZE=512МБ (панель в pickle ~219 МБ, дефолт 64 МБ мал);
#    с 2026-09-03 дополнительно ALPHA_EVAL_HORIZON_BARS=10 и ALPHA_TK_REBALANCE=10
#    (горизонт удержания = торговый день, книга держит состав те же 10 баров),
#    ALPHA_BEHAVIOR_KNOTS=src/foundation/behavior_knots_hourly.json (узлы ниш,
#    посчитанные на часовой панели) и ALPHA_ECON_GATE=1 (экономический гейт
#    стадии 2). Пул семян по умолчанию alpha_448_hourly, DAG по умолчанию 24.
#    Подготовка часового контура делается ОДИН раз:
#      PYTHONPATH=src .venv/bin/python scripts/build_seed_pool_hourly.py
#      ALPHA_BEHAVIOR_KNOTS=$PWD/src/foundation/behavior_knots_hourly.json \
#        PYTHONPATH=src .venv/bin/python scripts/build_behavior_knots.py \
#        --pool alpha_448_hourly --jobs 28
scripts/run_alpha.sh --name exp50 --contour intraday_hour \
    --fitness ic --fitness-book b1 \
    --epochs 100 --candidates 40 --parallel 25 --dags 12 \
    --seeds alpha_448 --model google/gemini-3.1-flash-lite
```

Аннуализация метрик берёт число баров в году из `ALPHA_ANNUAL_BARS`
(`src/foundation/annualization.py`), окна в барах (бета 250, прогрев вселенной 250,
ADV 60) не меняются: 250 часовых баров это около пяти торговых недель. Постобработка
получает контур ключом `--contour` от лончера и гоняет stage2/stage3/бэктест на часовой
панели; батарея гейтов та же (`ensemble`), бэктест-книга B2 k=3/n_drop=2 на окне `val`.

## Бэктест

`scripts/backtest.py` гоняет комбинацию отобранных факторов на произвольной панели.
Сигнал: центрированный pct-ранг каждого фактора со знаком, делённый на число факторов;
знаки по умолчанию каузальные (sign(rank_icir) на 2014-2022), look-ahead нет.

```bash
# отчётный портфель: бета-нейтральная книга b2, top k=3, n_drop=2,
# комбинация факторов exp_22, панель до 07.2026 (эти же значения дефолты)
PYTHONPATH=src .venv/bin/python scripts/backtest.py --exp 22 --book b2 \
    --k 3 --n-drop 2 --factors experiments/exp_22/selected \
    --panel data/panel_holdout_202603_202607

# long-only вариант того же портфеля: та же комбинация и панель, книга b1
PYTHONPATH=src .venv/bin/python scripts/backtest.py --exp 22 --book b1 \
    --k 3 --n-drop 2 --panel data/panel_holdout_202603_202607

# только окно допуска 2023-2024 на рабочей панели: --windows val
# не читает выборку 2025+, поэтому работает и до вскрытия
PYTHONPATH=src .venv/bin/python scripts/backtest.py --exp 22 --book b2 \
    --windows val --panel data/panel

# факторы другого эксперимента: --exp задаёт паспорт и замок выборки,
# --factors каталог с подкаталогами factor.py
PYTHONPATH=src .venv/bin/python scripts/backtest.py --exp 24 --book b2 \
    --factors experiments/exp_24/selected --panel data/panel
```

```text
--book B1|B2        b2 бета-нейтральные хвосты | b1 long-only        (b2)
--k N, --n-drop N   размер книги и замен за бар                      (3, 2)
--factors DIR       каталог отобранных факторов                      (experiments/exp_N/selected)
--panel DIR         каталог панели train/val/test.parquet            (data/panel_holdout_202603_202607)
--exp N             паспорт run_meta.json и замок отложенной выборки (22)
--windows LIST      full, val, w202501, w202601, w202603             (все пять)
--signs fit|val     каузальные знаки | знаки паспорта для сверки     (fit)
--fee-bps N         комиссия за сторону                              (3)
--out DIR           корень выхода, книга пишет в подкаталог b1|b2    (experiments/exp_N/backtest)
```

Конец симуляции это последний бар поданной панели; правый край окна режется по индексу,
левый край панели не трогается (гейт вселенной MIN_HISTORY_BARS=250 считает историю внутри
панели, срез слева оставляет книгу в деньгах на ~250 баров). Окна за пределами `val`
требуют вскрытой отложенной выборки (`experiments/exp_N/test/UNLOCKED_ONCE.flag`). Выход:
`metrics.{csv,json}` (строка = окно, с PnL бенчмарков), `equity_<окно>.csv`,
`fig_equity_<окно>.pdf|png` (стратегия против MCFTRR, IMOEX, RUONIA), кэш комбинации в
корне `backtest/`, общий для обеих книг.

## Графики

```bash
# метрики лучшего кандидата по эпохам; порт обязателен, прогоны живут на 6400+
PYTHONPATH=src .venv/bin/python scripts/plot_epoch_metrics.py \
    --redis-db 0 --redis-port 6400 --prefix alpha_factors \
    --name exp30 --out experiments/exp_30/plots

# каждый ребёнок эволюции точкой, линия лучшего, воронка валидности
PYTHONPATH=src .venv/bin/python scripts/plot_evo_children.py \
    --redis-db 0 --redis-port 6400 --prefix alpha_factors \
    --name exp30 --run-log experiments/logs/exp30_run.log \
    --out experiments/exp_30/plots

# кривые роста отобранных факторов и комбинации против RUONIA и IMOEX
PYTHONPATH=src .venv/bin/python scripts/plot_growth_selected.py \
    --exp 30 --fitness ic --out experiments/exp_30/plots
```

Графики бэктеста строит сам `scripts/backtest.py` при каждом запуске. Для первых двух
скриптов Redis прогона должен быть жив.

## Данные и конфигурация

Панель лежит в `data/panel/` тремя parquet-файлами с индексом `(begin, secid)`: train по
2022-12, val 2023-2024 (окно допуска stage2), test с 2025-01 (отложенная выборка).
Сборка из исходного архива и MOEX ISS: `make panel`; цены и дивиденды приведены к
непрерывным единицам через `shares_factor`, подробности в `data/README.md`. Панель с
барами до 2026-07-31 лежит в `data/panel_holdout_202603_202607`.

Каталог панели задаёт `ALPHA_PANEL_DIR` (эволюция) или `--panel` (бэктест). Цель эволюции
и книгу фитнеса лончер передаёт через `ALPHA_FITNESS_METRIC` и `ALPHA_FITNESS_BOOK`;
доступ к отложенной выборке закрыт `ALPHA_PARTITION` на уровне загрузчика.
`ALPHA_TK_TOPK` / `ALPHA_TK_NDROP` не переопределять (см. выше). Полный список переменных
и границы партиций: `src/alpha_factors/validate.py`, `src/foundation/splits.py`. Часть
констант читается на импорте модуля, поэтому переменные ставятся до старта процесса.

Разработка: `make help` (цели `env`, `test`, `lint`, `smoke`, `panel`), порядок работы в
[CONTRIBUTING.md](CONTRIBUTING.md).

## Диагностика

- `.env нет (OPENAI_API_KEY ...)`: создать `.env` со строкой `OPENAI_API_KEY=...`
- `tmux не найден ни в PATH`: `export PATH="$HOME/miniforge3/bin:$PATH"`
- `experiments/exp_N уже существует`: взять свободный номер или добавить `--resume`
- `redis :PORT db0 не пуста`: по номеру уже есть архив, другой `--name` либо `--resume`
- Номер эпохи не растёт, в логе `402`: кончился баланс OpenRouter, пополнить и `--resume`
- `holdout not yet unlocked for exp_N`: бэктест просит окна 2025+ до вскрытия, `--windows val`
- Книга стоит в деньгах первые ~250 баров: панель срезана слева, подавать полную

Отчёты: `docs/ml_methods_src/` (методы), `docs/holdout26_b2_k3n2_src/main.pdf` (сделки
портфеля k=3/n=2 за 2026 год), `docs/report_src5/`, `docs/ts_method_results_src/`,
`docs/papers/` (статьи). Инструкция запуска одним файлом: `launch_instructions.pdf`.
