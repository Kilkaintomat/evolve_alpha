# evolve_alpha

Эволюционный поиск альфа-факторов на акциях MOEX. LLM переписывает python-код факторов,
MAP-Elites (движок `gigaevo`) хранит лучших по нишам поведения, walk-forward симуляция
по правилам `../ТЗ.txt` считает фитнес. Отобранные факторы проходят статистические тесты,
собираются сводной моделью в портфель и один раз проверяются на отложенной выборке.

Кандидат это детерминированная функция `entrypoint(panel) -> factor[begin, secid]` без
обучаемых параметров. Продукт: библиотека независимых факторов плюс сводный композит с
карточками метрик, а не готовая абсолютная стратегия.

Данные: дневные бары 49 имён MOEX, борд TQBR. Универсум кросс-секционный, ранжирование
считается на каждом баре.

## Содержание

- [Три слоя кода](#три-слоя-кода)
- [Конвейер](#конвейер)
- [Быстрый старт](#быстрый-старт)
- [Запуск эволюции](#запуск-эволюции)
  - [Параметры](#параметры)
  - [Что означает `--walkforward`](#что-означает---walkforward)
  - [Контракт задачи](#контракт-задачи)
  - [Постобработка](#постобработка)
- [Остановка и возобновление](#остановка-и-возобновление)
- [Данные](#данные)
- [Фитнес-функция: как менять](#фитнес-функция-как-менять)
- [Переменные окружения](#переменные-окружения-alpha_)
- [Структура репозитория](#структура-репозитория)
- [Отложенная выборка](#отложенная-выборка)
- [Дальше читать](#дальше-читать)

## Три слоя кода

| Слой | Каталог | Роль | Видит ли LLM |
|---|---|---|---|
| Движок | `src/gigaevo_core/` | LLM + MAP-Elites, DAG-исполнение кандидатов, Redis-хранилище. Заморожен как `core-v1`, переносится без правок | нет |
| Харнесс | `src/foundation/` | Доступ к данным, партиции, walk-forward, протокол оценки. Невидим для LLM по контракту (leak-guard запрещает импорт) | нет |
| Домен | `src/alpha_factors/`, `src/factor_research/`, `src/factor_portfolio/` | Фитнес и оси MAP-Elites, сиды, статистический отбор, симулятор и сводные модели | частично (сиды и `task_description.txt`) |

Новую логику домена добавляют в `src/alpha_factors/` и в Hydra-конфиги, а не в `src/gigaevo_core/`.

## Конвейер

```
build_panel.py  ->  эволюция (run.py)  ->  build_experiment.py  ->  run_stage2.py  ->  run_stage3.py
данные + ТЗ-поля    фитнес walk-forward    архив из Redis          статтесты (VAL)     чемпион + отбор
```

1. **Панель.** `scripts/build_panel.py` собирает `data/panel/{train,val,test}.parquet`.
2. **Эволюция.** `src/gigaevo_core/run.py` крутит петлю мутаций, фитнес каждого кандидата
   считает `src/alpha_factors/validate.py`.
3. **Архив.** `scripts/build_experiment.py` выгружает финальный архив из Redis в `experiments/exp_N/`.
4. **Статфильтры (stage2).** `scripts/run_stage2.py`: дедуп, leak-проверка, гейты на VAL.
5. **Чемпион (stage3).** `scripts/run_stage3.py`: библиотека, сводная модель, однократный
   прогон на отложенной выборке.

## Быстрый старт

```bash
cd /home/kulichenko/trading/evolve_alpha

# окружение: python 3.12, .venv из requirements (точный срез в requirements.lock.txt)
.venv/bin/python --version          # ожидается 3.12.x

# ключ OpenRouter кладётся в .env как OPENAI_API_KEY (несмотря на OpenAI-имя)
cat .env                            # OPENAI_API_KEY=...

# тесты (578 штук: инварианты симулятора по пунктам ТЗ, walk-forward, гейты, leak-проверки)
PYTHONPATH=src .venv/bin/python -m pytest tests/
```

`.venv` это симлинк на `../evolve_strategies/gigaevo_env` (в git не входит). Движок
`gigaevo` установлен editable из `src/gigaevo_core` (см. `pyproject.toml`).

## Запуск эволюции

Одна команда делает всё: собирает контракт задачи, поднимает свой Redis, гоняет эволюцию
и сразу за ней постобработку с бэктестом и графиками.

```bash
scripts/run_alpha.sh --name exp20 --model google/gemini-3.1-flash-lite \
  --epochs 50 --candidates 40 --parallel 70 --fitness rank_ic
```

Скрипт сам создаёт detached-сессию `tmux` (правило проекта из `CLAUDE.md`), поэтому
оборачивать его в `tmux new-session` не нужно. Перед боевым запуском полезно посмотреть
план: `--dry-run` печатает все команды и выходит, ничего не запуская.

### Параметры

Каждый параметр задаётся один раз в командной строке. В коде их переопределять не нужно:
`--fitness`, например, идёт одним значением и в сборку контракта, и в переменную
`ALPHA_FITNESS_METRIC` эволюции, и в стадии постобработки.

| Ключ | Что задаёт | По умолчанию |
|---|---|---|
| `--name expN` \| `N` | номер прогона: каталог `experiments/exp_N`, сессия `alpha_expN`, свой Redis. Обязан быть числом, потому что стадии постобработки принимают `--exp <int>` | обязателен |
| `--model` | любой id модели OpenRouter, уходит в `ALPHA_LLM_MODEL` (конфиг `llm=openrouter`) | обязателен |
| `--epochs N` | число поколений (`max_generations`) | обязателен |
| `--candidates N` | сколько кандидатов LLM порождает за поколение (`max_mutations_per_generation`) | обязателен |
| `--parallel N` | сколько кандидатов одновременно в работе (`engine_config.max_in_flight`) | обязателен |
| `--fitness` | цель эволюции: `calmar`, `sharpe`, `sortino`, `net_pnl`, `rank_ic`, `ricir`, `martin`, `tk_martin`, `tk_pnl_ulcer` | обязателен |
| `--seeds` | пул семян из `src/seed_pools/` | `alpha_448` |
| `--dags N` | сколько DAG считаются параллельно (`max_concurrent_dags`), упирается в CPU | четверть ядер |
| `--walkforward` | включить свою геометрию окон walk-forward и гейт устойчивости по ним | выключено |
| `--wf-lookback N` | сколько дней смотрим назад; строго больше 30 | 100 |
| `--wf-test N` | на скольких днях применяем как тест; шаг окна равен этой длине | 30 |
| `--open-holdout` | вскрыть отложенную выборку 2024+ (однократно на номер прогона) | закрыта |
| `--resume` | продолжить прерванный прогон: тот же Redis, тот же номер | новый прогон |
| `--dry-run` | напечатать план и выйти | — |

Набор значений `--fitness` читается из `src/alpha_factors/validate.py`, поэтому новая
метрика становится доступной в лончере сразу после добавления туда
(см. [Фитнес](#фитнес-функция-как-менять)).

### Что означает `--walkforward`

Факторы отбираются на окне длиной `--wf-lookback` дней и применяются на следующих
`--wf-test` днях как тест. Окна идут подряд по всему периоду отбора, и кандидат обязан
держаться на всех, а не на одном удачном.

```bash
scripts/run_alpha.sh --name exp21 --model google/gemini-3.1-flash-lite \
  --epochs 50 --candidates 40 --parallel 70 --fitness ricir \
  --walkforward --wf-lookback 250 --wf-test 60
```

Флаг работает в обе стороны. В фитнесе он задаёт геометрию walk-forward симуляции
(`ALPHA_WF_LOOKBACK`, `ALPHA_WF_TEST`, `ALPHA_WF_STEP`). В отборе он включает
`run_stage2.py --block-consistency`: кандидат допускается, только если доля прибыльных
тест-окон не ниже `ALPHA_BLOCK_POS_MIN` (0.55) и просадка внутри худшего окна не выше
`ALPHA_WORST_BLOCK_MDD` (0.35). На окне отбора 2022-01-03..2023-12-29 (506 торговых дней)
дефолтные 30 дней дают 17 окон, `--wf-test 60` даёт девять. Геометрия и число окон
печатаются в шапку `stage2_report.md` и в `stage2_report.json`.

### Контракт задачи

`scripts/build_run_contract.py` собирает `src/alpha_factors_run/<name>` перед каждым
запуском. Семена не копируются: `initial_programs` это симлинк на
`src/seed_pools/alpha_448`, то есть пул один на все прогоны. `context.py` и `validate.py`
берутся из `src/alpha_factors` с проверкой sha256, `helper.py` дополняется ре-экспортом
пуловых операторов (`SIGNEDPOWER`, `SLOPE_T`, `RSQUARE_T` и ещё 15), а
`task_description.txt` и `metrics.yaml` генерируются под выбранный фитнес. Снапшоты
`src/alpha_factors_exp*` остались от прошлых прогонов и больше не создаются.

### Постобработка

`scripts/postrun_alpha.sh` запускается автоматически после эволюции и делает всё
подряд, результат складывается в `experiments/exp_N/`:

| Шаг | Что даёт |
|---|---|
| `build_experiment.py` | `all_elites/` с кодом, метриками и `insights.md` на каждый фактор, `SUMMARY.md`, `exp_meta.json` |
| `plot_evo_children.py` | `plots/evo_children.png`, `plots/metrics_children.png` |
| `run_stage2.py` | статистические гейты на невиданном VAL 2022-2023, `stage2_report.{json,md}` |
| `run_stage3.py` | библиотека, гонка сводных моделей, бэктест чемпиона, `champion/` |
| `selection_no_cluster.json` | список допущенных факторов |
| `plot_growth_selected.py` | `plots/fig_growth_compare_{full,val}.pdf`, с `--open-holdout` ещё и `_test` |

Отдельно постобработку можно перезапустить руками, если, например, нужен другой набор
гейтов:

```bash
bash scripts/postrun_alpha.sh --exp 20 --fitness rank_ic --redis-port 6400 \
  --contract-dir "$PWD/src/alpha_factors_run/exp20" --wf-test 60 --block-consistency
```

## Остановка и возобновление

Останавливать прогон через `tmux kill-session` нельзя: он шлёт SIGHUP, движок его не
обрабатывает и умирает на полуслове. Правильный способ:

```bash
scripts/stop_alpha.sh --name exp20              # SIGTERM + снимок архива на диск
scripts/stop_alpha.sh --name exp20 --shutdown   # то же + погасить Redis и снять сессию
```

Скрипт шлёт SIGTERM процессу эволюции (движок ловит его в `serve_until_signal` и доводит
до конца `engine.stop()` и `dag.stop()`), ждёт штатного выхода, затем снимает синхронный
снимок Redis. Ключ `--force` добивает процесс SIGKILL, если он не вышел за `--timeout`
(по умолчанию 120 с); архив при этом уцелеет, потому что снимок делается уже после
остановки.

Возобновление после остановки или падения:

```bash
scripts/run_alpha.sh --name exp20 --resume --model google/gemini-3.1-flash-lite \
  --epochs 100 --candidates 40 --parallel 70 --fitness rank_ic
```

`--resume` берёт порт из существующего `.redis_runtime_exp20/redis.conf`, поднимает
Redis (он читает снимок с диска) и передаёт движку `redis.resume=true`. Движок возвращает
зависшие `RUNNING` в очередь, восстанавливает счётчик поколений и состояние MAP-Elites,
а семена заново не грузит:

```
резюм: контракт совпадает с прошлым (fitness=rank_ic, seeds=alpha_448, lambda=12.4)
[EvolutionEngine] Restored total_generations=3
[MapElitesMultiIsland] Restored generation=4, last_migration=0
Resumed with 706 existing programs
```

Контракт при резюме сверяется с `BUILD_INFO.json` прошлой сборки: попытка продолжить
прогон с другим `--fitness`, `--seeds` или λ отклоняется до того, как что-либо запустится.
Менять число эпох, модель и параллелизм при этом можно свободно.

Архив переживает жёсткое падение. Redis пишет периодические снимки (`save 300 100` и
`save 60 10000` в генерируемом конфиге), плюс `run_alpha.sh` делает синхронный снимок
сразу после эволюции. Проверено: `kill -9` процессу Redis, перезапуск из того же
конфига, 961 ключ на месте.

## Данные

Панель лежит в `data/panel/` тремя parquet-файлами по партициям:

| Файл | Партиция | Период |
|---|---|---|
| `data/panel/train.parquet` | TRAIN | c 2013-03 (warmup) по 2021-12 |
| `data/panel/val.parquet` | VAL | 2022-01 по 2023-12 |
| `data/panel/test.parquet` | TEST | 2024-01 и позже (отложенная выборка) |

Панель индексирована парой `(begin, secid)`: `begin` это дата бара, `secid` тикер MOEX.
Границы партиций заданы в `src/foundation/splits.py`.

### Сборка панели

```bash
scripts/fetch_ohlcv.py          # OHLCV и vwap с MOEX ISS (борд TQBR)
scripts/fetch_market_indices.py # IMOEX, MCFTRR
scripts/build_panel.py          # склейка с 1_day_ticker_data.zip -> data/panel/*.parquet
```

Исходник цен и дивидендов `data/1_day_ticker_data.zip` в git не входит, поставляется
отдельно (sha256 в `data/README.md`). `build_panel.py` детектит день фактического
ребейза сплита (VTBR x5000, GMKN x100), считает полную доходность по формуле ТЗ и пишет
`shares_factor` для симулятора.

### Колонки панели

Кандидату отдаются только столбцы без будущей информации (`src/foundation/panel_loader.py`,
`_EXPOSED_COLUMNS`):

| Столбец | Смысл |
|---|---|
| `close`, `adj_close` | цена закрытия и скорректированная на сплиты/дивиденды |
| `ret` | дневная доходность |
| `dividend`, `div_yield` | дивиденд на бар и его доходность |
| `shares_factor` | коэффициент сплита для пересчёта позиций |
| `open`, `high`, `low` | OHLC |
| `volume`, `value`, `vwap`, `turnover` | объём в штуках и в деньгах, средневзвешенная цена, оборачиваемость |
| `cap`, `sector` | рыночная капитализация и сектор (для Alpha101-формул с нейтрализацией) |
| `imoex`, `mkt_ret` | индекс IMOEX и рыночная доходность |
| `usdrub`, `ruonia`, `brent` | курс, ставка RUONIA, нефть Brent |

Столбцы с форвардной информацией (`fwd_ret`, `fwd_resid`, `target`, `future_ret`)
удаляются при загрузке и кандидату не видны. IC и RankIC движок считает сам против
резидуальной форвардной доходности (t+2).

## Фитнес-функция: как менять

Фитнес выбирается переменной `ALPHA_FITNESS_METRIC` (по умолчанию `calmar`). Логика в
`src/alpha_factors/validate.py`, финальная сборка `out["fitness"]` около строк 498-520.

### Переключить на существующую метрику

Достаточно задать переменную окружения при запуске `run.py`:

| `ALPHA_FITNESS_METRIC` | Что оптимизируется |
|---|---|
| `calmar` (по умолчанию) | Calmar walk-forward книги ТЗ |
| `sharpe` | годовой Sharpe над RUONIA |
| `sortino` | Sortino над RUONIA |
| `net_pnl` | накопленный PnL за minitest-период |
| `rank_ic` | средний RankIC (x100), чистый ранжирующий скилл |
| `ricir` | годовой recency-взвешенный RankICIR минус штраф за оборот |
| `martin` | recency-Martin оверлея минус штраф за оборот |
| `tk_pnl_ulcer` | `net_pnl - λ * Ulcer` форвардных сегментов; λ через `ALPHA_ULCER_LAMBDA` (дефолт 12.4) |
| `tk_martin` | Martin-ratio хвостового сигнала |

Пример: `ALPHA_FITNESS_METRIC=ricir .venv/bin/python src/gigaevo_core/run.py ...`

Список допустимых значений жёстко проверяется на импорте (`_VALID_FITNESS` в `validate.py`):
опечатка в имени метрики роняет запуск сразу, без тихого отката на `calmar`.

### Добавить новую метрику

1. В `src/alpha_factors/validate.py`: добавить имя в множество `_VALID_FITNESS`, посчитать
   значение внутри `validate()` и присвоить его `out["fitness"]` в блоке выбора метрики
   (около строк 507-518).
2. В `src/alpha_factors/metrics.yaml`: зарегистрировать ключ метрики (границы, знак,
   `include_in_prompts`), чтобы движок принимал его в архив и, при желании, показывал LLM.
3. Прогнать тесты: `PYTHONPATH=src .venv/bin/python -m pytest tests/`.

Метрика книги считается на walk-forward симуляции (`src/foundation/tz_walkforward.py`),
метрики IC-семейства на резидуальной форвардной доходности. Осторожно: часть констант
(например `ULCER_LAMBDA`, границы партиций) читается на импорте модуля, поэтому меняющие
их переменные окружения надо ставить до старта процесса.

## Переменные окружения (`ALPHA_*`)

| Переменная | Значения | Роль |
|---|---|---|
| `ALPHA_FITNESS_METRIC` | см. таблицу выше | цель эволюции |
| `ALPHA_BOOK` | `long`, `long_short` | режим книги (лонги в кэш RUONIA либо лонг/шорт долларно-нейтрально) |
| `ALPHA_ULCER_LAMBDA` | float (дефолт 12.4) | вес Ulcer в `tk_pnl_ulcer` |
| `ALPHA_TARGET_MODE` | `market`, `ruonia_excess` | таргет IC: рынок либо доход сверх RUONIA |
| `ALPHA_PARTITION` | `train_val` (дефолт), `test` | физический лок доступа к отложенной выборке 2024+ |
| `ALPHA_TRAIN_END`, `ALPHA_VAL_START`, `ALPHA_VAL_END` | даты | границы партиций (дефолты в `splits.py`) |
| `ALPHA_GATE_START`, `ALPHA_GATE_END` | даты | окно гейтов stage2 |
| `ALPHA_REDIS_PORT`, `ALPHA_REDIS_DB` | int | подключение к Redis |
| `OMP_NUM_THREADS` и родственные | `1` | пиннинг потоков BLAS против оверсабскрайба под высокий параллелизм DAG |

Полный список читается прямо из `os.environ` в `src/alpha_factors/validate.py`,
`src/foundation/*`, `src/factor_portfolio/tz_sim.py`.

## Структура репозитория

| Путь | Что это |
|---|---|
| `src/gigaevo_core/` | движок LLM + MAP-Elites (заморожен `core-v1`), точка входа `run.py` |
| `src/foundation/` | харнесс: `panel_loader.py`, `splits.py`, `eval_protocol.py`, `tz_walkforward.py`, `market_series.py`, `scoring.py` |
| `src/alpha_factors/` | задача для LLM: `validate.py` (фитнес), `metrics.yaml`, `task_description.txt`, `helper.py`, `initial_programs/` (60 сидов) |
| `src/alpha_factors_exp{13,14,17,18,19}/`, `src/alpha_factors_tk_*/` | замороженные снимки задачи под конкретные эксперименты |
| `src/factor_research/` | статотбор: `dedup.py` (AST), `leakcheck.py`, `pool.py` (гейты, DSR, PBO), `ic_metrics.py` |
| `src/factor_portfolio/` | `tz_sim.py` (симулятор ТЗ), `combiner.py` (сводные модели), `ls_frictions.py`, `backtest.py`, `report.py` |
| `src/seed_pools/` | пулы сидов: `alpha101`, `alpha158`, `alpha191`, `alpha_150`, `alpha_448` |
| `scripts/` | `build_panel.py`, `fetch_*.py`, `build_experiment.py`, `run_stage2.py`, `run_stage3.py` плюс лончеры `launch_exp*.sh` |
| `configs/` | вспомогательные конфиги (`wf_contour.env`); `experiment_factor.yaml` помечен DEPRECATED |
| `data/` | `panel/*.parquet` и `README.md` с sha256 исходника |
| `experiments/` | артефакты прогонов: `exp_N/SUMMARY.md`, `stage2_report.md`, `champion/`, `all_elites/` |
| `tests/` | 578 тестов (`PYTHONPATH=src .venv/bin/python -m pytest tests/`) |
| `docs/` | архитектура, PDF-отчёты, `history/` (журнал прогонов), `papers/` |
| `.planning/` | артефакты GSD-планирования (PROJECT, ROADMAP, phases) |

## Отложенная выборка

Данные 2024+ это отложенная выборка ТЗ (п.2). Доступ к `data/panel/test.parquet` закрыт
переменной `ALPHA_PARTITION`: `panel_loader.py` пускает партицию `test` только при
`ALPHA_PARTITION=test`, которую выставляет финальным шагом лишь `run_stage3.py` без
`--skip-holdout`.

Дисциплина: зачётный прогон объявляется заранее (протокол, режим гейтов и книги
фиксируются до старта), результат публикуется каким вышел, без пересмотра порогов после
вскрытия. Каждое касание 2024+ логируется. История предрегистраций и вскрытий:
`docs/history/RUNBOOK.md`.

## Дальше читать

- `docs/ARCHITECTURE.md`: детальная архитектура трёх слоёв и стадий.
- `docs/history/RESULTS.md`, `docs/history/RUNBOOK.md`: исторический журнал прогонов
  exp_1..exp_16 и дисциплина холдаута (архив, под текущий контур не переписывается).
- `docs/factor_evolution_fitness_benchmarks.md`: обзор литературы по фитнесам эволюции.
- `docs/alpha_factors_report.pdf`: методология отбора.
- `CLAUDE.md`: правила работы в репозитории (tmux для долгих задач, стиль текстов).
