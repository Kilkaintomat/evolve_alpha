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
- [Постобработка: stage2 и stage3](#постобработка-stage2-и-stage3)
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

# тесты (509 штук: инварианты симулятора по пунктам ТЗ, walk-forward, гейты, leak-проверки)
PYTHONPATH=src .venv/bin/python -m pytest tests/
```

`.venv` это симлинк на `../evolve_strategies/gigaevo_env` (в git не входит). Движок
`gigaevo` установлен editable из `src/gigaevo_core` (см. `pyproject.toml`).

## Запуск эволюции

Долгие прогоны запускаются только в отдельной сессии `tmux`, прогресс смотрится по логу
(правило проекта, `CLAUDE.md`). Готовый лончер поднимает Redis, ставит потоковые лимиты
BLAS и стартует прогон:

```bash
tmux new-session -d -s exp171819 \
  'bash scripts/launch_exp171819.sh 2>&1 | tee experiments/logs/exp171819_launch.log'
tmux ls | grep exp171819            # проверить, что сессия жива
```

Лончер `scripts/launch_exp171819.sh` это пример на три параллельных прогона A/B/C по цели
эволюции (`tk_pnl_ulcer` / `ricir` / `rank_ic`) на пуле сидов `src/seed_pools/alpha_448`,
каждый на своём Redis. Под свой эксперимент копируется и правится один этот файл.

Прямой вызов движка без лончера:

```bash
env PYTHONPATH=src \
    ALPHA_FITNESS_METRIC=tk_pnl_ulcer ALPHA_ULCER_LAMBDA=12.4 \
    ALPHA_BOOK=long ALPHA_TARGET_MODE=ruonia_excess \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 \
  .venv/bin/python src/gigaevo_core/run.py \
    problem.name=alpha_factors problem.dir=$PWD/src/alpha_factors experiment=alpha_factors \
    algorithm=factor_3d_roles_wide llm=gemini31_flash_lite \
    max_generations=50 redis.host=127.0.0.1 redis.port=6393 redis.db=0 \
    max_concurrent_dags=12 engine_config.max_in_flight=70 max_mutations_per_generation=40
```

Ключевые аргументы:

| Аргумент | Что задаёт |
|---|---|
| `problem.dir` | каталог задачи для LLM (`validate.py`, `metrics.yaml`, `task_description.txt`, `initial_programs/`) |
| `algorithm` | Hydra-конфиг MAP-Elites (`factor_3d_roles_wide` = сетка ниш 6x10x5) |
| `llm` | бэкенд LLM из `src/gigaevo_core/config/llm/` |
| `max_generations` | число поколений |
| `redis.port` / `redis.db` | хранилище архива; у каждого параллельного прогона свой Redis |
| `max_concurrent_dags` / `engine_config.max_in_flight` | параллелизм под число ядер CPU |

Переключение цели эволюции и режима книги идёт через переменные окружения `ALPHA_*`
(см. [Фитнес](#фитнес-функция-как-менять) и [Переменные окружения](#переменные-окружения-alpha_)).

## Постобработка: stage2 и stage3

После остановки петли (достигнут `max_generations` или снят вручную):

```bash
# 1) выгрузить финальный архив из Redis
env PYTHONPATH=src .venv/bin/python scripts/build_experiment.py --exp 17 --redis-db 0

# 2) статистические гейты на VAL (дедуп -> leak-проверка -> t-stat/DSR/ICIR/PBO)
env PYTHONPATH=src .venv/bin/python scripts/run_stage2.py --exp 17 --gates paper_strict --book long_only

# 3) библиотека + сводная модель + бэктест чемпиона (без отложенной выборки)
env PYTHONPATH=src .venv/bin/python scripts/run_stage3.py --exp 17 --combiner auto --book long_only --skip-holdout
```

- `run_stage2.py --gates`: `research_relaxed` (t>=2 + FDR, разведка) или `paper_strict`
  (t>=3 по HLZ, DSR>=0.95, PBO-гейт, зачётный режим). Режим печатается в шапку
  `stage2_report.md`.
- `run_stage3.py --skip-holdout` не вскрывает 2024+. Убрать флаг только для зачётного
  однократного прогона (см. [Отложенная выборка](#отложенная-выборка)).
- Артефакты пишутся в `experiments/exp_N/`: `all_elites/`, `stage2_report.{json,md}`,
  `champion/`, `SUMMARY.md`.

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
| `tests/` | 509 тестов (`PYTHONPATH=src .venv/bin/python -m pytest tests/`) |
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
