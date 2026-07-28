# evolve_alpha

Конвейер эволюционного поиска альфа-факторов на акциях MOEX. LLM переписывает python-код
факторов, MAP-Elites хранит лучших по нишам поведения, walk-forward симуляция по правилам
`../ТЗ.txt` считает фитнес. Отобранные факторы проходят статистические тесты, собираются
сводной моделью в портфель и один раз проверяются на отложенной выборке.

| | |
|---|---|
| Статус | исследовательский конвейер, прогоны запускаются вручную на одной машине |
| Язык | Python 3.12 (`>=3.12,<3.13`), Bash для запуска |
| Платформа | Linux |
| Тесты | 578 тестов pytest, запуск вручную, автоматической сборки нет |
| Данные | дневные бары 49 имён MOEX, борд TQBR, 2013-03 и позже |
| Лицензия | не назначена |

## Содержание

- [Обзор](#обзор)
- [Требования](#требования)
- [Установка](#установка)
- [Быстрый старт](#быстрый-старт)
- [Запуск прогона](#запуск-прогона)
  - [Два способа запуска](#два-способа-запуска)
  - [Параметры](#параметры)
  - [Наблюдение за прогоном](#наблюдение-за-прогоном)
  - [Остановка и продолжение](#остановка-и-продолжение)
  - [Артефакты прогона](#артефакты-прогона)
- [Архитектура](#архитектура)
  - [Слои кода](#слои-кода)
  - [Конвейер](#конвейер)
  - [Контракт задачи](#контракт-задачи)
  - [Walk-forward и ключ `--walkforward`](#walk-forward-и-ключ---walkforward)
  - [Отложенная выборка](#отложенная-выборка)
- [Данные](#данные)
- [Конфигурация](#конфигурация)
  - [Фитнес-функция](#фитнес-функция)
  - [Переменные окружения](#переменные-окружения)
- [Разработка](#разработка)
- [Диагностика](#диагностика)
- [Документация](#документация)

## Обзор

Кандидат это детерминированная функция `entrypoint(panel) -> factor[begin, secid]` без
обучаемых параметров. Универсум кросс-секционный, ранжирование считается на каждом баре.

Что делает конвейер:

1. Загружает пул семян (готовые факторы из Alpha101, Alpha158, Alpha191) в архив
   MAP-Elites.
2. Отбирает родителей из архива, просит LLM переписать их код, считает фитнес каждого
   кандидата на walk-forward симуляции и кладёт в нишу поведения.
3. По окончании эволюции применяет к архиву статистические фильтры на выборке, которая в
   эволюции не участвовала, собирает библиотеку факторов и композит, строит графики.

Что на выходе: библиотека независимых факторов и сводный композит с карточками метрик в
`experiments/exp_N/`. Готовой торговой стратегии на выходе нет.

Ограничения, которые стоит знать до запуска:

- Прогон стоит денег: каждая мутация это запрос к платной модели через OpenRouter.
- Исходные данные цен и дивидендов в репозиторий не входят, панель собирается отдельно.
- Отложенная выборка 2024 года и позже вскрывается один раз на номер эксперимента, это
  проверяется на уровне загрузчика данных.
- Прогон занимает машину надолго и держит архив в Redis, размер снимка от 312 МБ на
  коротком прогоне exp20 до 2.3 ГБ на 50-эпохном exp17.

## Требования

| Компонент | Значение | Проверка |
|---|---|---|
| Python | 3.12.x в `.venv` | `.venv/bin/python --version` |
| Redis | бинарь `../evolve_strategies/gigaevo_env/bin/redis-server` | `ls -l ../evolve_strategies/gigaevo_env/bin/redis-server` |
| tmux | в `PATH` или `~/miniforge3/bin/tmux` | `tmux -V` |
| Ключ LLM | `OPENAI_API_KEY` в `.env`, ключ OpenRouter | `grep -c OPENAI_API_KEY .env` |
| Панель | `data/panel/{train,val,test}.parquet` | `ls -lh data/panel/` |
| CPU | многоядерная машина: по умолчанию под параллельные DAG берётся четверть ядер, на текущей машине это 14 из 56 | `nproc` |
| Память | архив прогона целиком лежит в Redis, счёт идёт на гигабайты | `free -g` |

## Установка

```bash
cd /home/kulichenko/trading/evolve_alpha

# 1. интерпретатор и зависимости
.venv/bin/python --version                    # ожидается 3.12.x
PYTHONPATH=src .venv/bin/python -c "import gigaevo, pandas, redis; print('ok')"

# 2. ключ OpenRouter (имя переменной осталось от OpenAI-совместимого клиента)
grep -q OPENAI_API_KEY .env || printf 'OPENAI_API_KEY=sk-or-...\n' >> .env

# 3. тесты
PYTHONPATH=src .venv/bin/python -m pytest tests/
```

`.venv` это символьная ссылка на `../evolve_strategies/gigaevo_env`, в git она не входит.
Движок `gigaevo` установлен из `src/gigaevo_core` в режиме editable, объявление в
`pyproject.toml`. Точные версии всех 192 пакетов зафиксированы в `requirements.lock.txt`
(срез `pip freeze`), `requirements.txt` описывает то же окружение без жёстких версий.

## Быстрый старт

```bash
# 1. проверить план запуска, ничего не запуская
scripts/run_alpha.sh --name exp21 --model google/gemini-3.1-flash-lite \
  --epochs 3 --candidates 8 --parallel 20 --fitness rank_ic --dry-run

# 2. запустить короткий прогон
scripts/run_alpha.sh --name exp21 --model google/gemini-3.1-flash-lite \
  --epochs 3 --candidates 8 --parallel 20 --fitness rank_ic

# 3. смотреть за прогоном
tail -f experiments/logs/exp21_launch.log

# 4. посмотреть результат
cat experiments/exp_21/SUMMARY.md
ls experiments/exp_21/plots/
```

Три эпохи по восемь кандидатов проходят за минуты и стоят копейки, этого достаточно,
чтобы проверить окружение целиком: контракт, Redis, обращения к модели, все стадии
постобработки и графики. Полный прогон отличается только значениями `--epochs`,
`--candidates` и `--parallel`.

## Запуск прогона

`scripts/run_alpha.sh` это единственный скрипт запуска. Он выполняет один прогон целиком:
собирает контракт задачи, поднимает отдельный Redis, выполняет эволюцию и сразу за ней
постобработку с бэктестом и графиками. Скриптов под конкретные номера экспериментов и
запуска нескольких прогонов одной командой в проекте нет: второй прогон это второй вызов
скрипта с другим `--name`.

Скрипт сам создаёт detached-сессию `tmux` с именем `alpha_<name>` и перезапускается внутри
неё, поэтому оборачивать вызов в `tmux new-session` не нужно, а разрыв SSH прогон не
прерывает.

### Два способа запуска

Ключами командной строки:

```bash
scripts/run_alpha.sh --name exp20 --model google/gemini-3.1-flash-lite \
  --epochs 50 --candidates 40 --parallel 70 --fitness rank_ic
```

Без ключей. Скрипт спросит те же значения в диалоге, подставит в скобках значения по
умолчанию, проверит каждый ответ и покажет итоговую команду перед стартом:

```
$ scripts/run_alpha.sh
Параметры прогона. Enter принимает значение в скобках.
Номер прогона (каталог experiments/exp_N) [100]:
Модель OpenRouter [google/gemini-3.1-flash-lite]:
Эпох (поколений) [50]:
Кандидатов за эпоху [40]:
Мутаций одновременно в работе [70]:
Фитнес, допустимые значения: calmar martin net_pnl rank_ic ricir sharpe sortino tk_martin tk_pnl_ulcer
Фитнес [ricir]:
Пулы семян: alpha101 alpha158 alpha191 alpha_150 alpha_448
Пул семян [alpha_448]:

Команда прогона: scripts/run_alpha.sh --name exp100 --model google/gemini-3.1-flash-lite --epochs 50 --candidates 40 --parallel 70 --fitness ricir --seeds alpha_448 --dags 14
Запускать [y]:
```

Ключи и диалог дают один и тот же набор значений. Часть параметров можно задать ключами,
тогда скрипт спросит только недостающие. Диалог включается, только если скрипт запущен в
терминале: при запуске из другого скрипта или из cron пропущенный ключ это ошибка с кодом
возврата 2.

### Параметры

Каждый параметр задаётся один раз при запуске, дублировать его в коде не нужно. Значение
`--fitness`, например, уходит одновременно в сборку контракта, в переменную
`ALPHA_FITNESS_METRIC` для эволюции и в стадии постобработки.

| Ключ | Что задаёт | По умолчанию |
|---|---|---|
| `--name expN` \| `N` | номер прогона: каталог `experiments/exp_N`, сессия `alpha_expN`, отдельный Redis. Обязан быть числом, потому что стадии постобработки принимают `--exp <int>` | спрашивается, предлагается следующий номер после максимального занятого |
| `--model` | любой id модели OpenRouter, уходит в `ALPHA_LLM_MODEL` (конфиг `llm=openrouter`) | спрашивается, `google/gemini-3.1-flash-lite` |
| `--epochs N` | число поколений (`max_generations`) | спрашивается, 50 |
| `--candidates N` | сколько кандидатов LLM порождает за поколение (`max_mutations_per_generation`) | спрашивается, 40 |
| `--parallel N` | сколько мутаций одновременно в работе (`engine_config.max_in_flight`) | спрашивается, 70 |
| `--fitness` | цель эволюции, список в разделе [Фитнес-функция](#фитнес-функция) | спрашивается, `ricir` |
| `--seeds` | пул семян из `src/seed_pools/` | спрашивается, `alpha_448` |
| `--dags N` | сколько DAG считаются параллельно (`max_concurrent_dags`), упирается в число ядер | четверть ядер |
| `--walkforward` | своя геометрия окон walk-forward плюс гейт устойчивости по этим окнам | выключено |
| `--wf-lookback N` | длина окна отбора в днях, строго больше 30 | 100 |
| `--wf-test N` | длина форвардного окна в днях, шаг сдвига равен ей | 30 |
| `--open-holdout` | вскрыть отложенную выборку 2024+ (один раз на номер прогона) | закрыта |
| `--resume` | продолжить прерванный прогон: тот же Redis, тот же номер | новый прогон |
| `--dry-run` | напечатать план и выйти | выключено |

Диалог запускается, если не задан хотя бы один из первых шести параметров, и проходит по
всем семи: значения, заданные ключами, подставляются в вопросы как значения по умолчанию.
Остальные ключи в диалоге не участвуют и задаются только из командной строки.

Пулы семян: `alpha101` (101 фактор), `alpha158` (158), `alpha191` (191), `alpha_150`
(150), `alpha_448` (448, объединение проверенных). Набор значений `--fitness` читается
из `src/alpha_factors/validate.py`, поэтому новая метрика становится доступной при
запуске сразу после добавления туда.

### Наблюдение за прогоном

| Что смотреть | Команда |
|---|---|
| Ход прогона по шагам | `tail -f experiments/logs/<name>_launch.log` |
| Подробный лог эволюции | `tail -f experiments/logs/<name>_run.log` |
| Сессия целиком | `tmux attach -t alpha_<name>` (выход `Ctrl-b d`) |
| Живые процессы и порт Redis | `ps -p $(cat experiments/logs/<name>_run.pid)` |
| Список прогонов | `tmux ls` |

### Остановка и продолжение

Останавливать прогон через `tmux kill-session` нельзя: эта команда шлёт SIGHUP, движок
его не обрабатывает и завершается на середине шага. Штатный способ:

```bash
scripts/stop_alpha.sh --name exp20              # SIGTERM и снимок архива на диск
scripts/stop_alpha.sh --name exp20 --shutdown   # то же, плюс погасить Redis и снять сессию
```

Скрипт шлёт SIGTERM процессу эволюции (движок ловит его в `serve_until_signal` и доводит
до конца `engine.stop()` и `dag.stop()`), ждёт штатного выхода, затем снимает синхронный
снимок Redis. Ключ `--force` посылает SIGKILL, если процесс не вышел за `--timeout`
(по умолчанию 120 секунд); архив при этом сохраняется, потому что снимок делается уже
после остановки процесса.

Продолжение после остановки или падения:

```bash
scripts/run_alpha.sh --name exp20 --resume --model google/gemini-3.1-flash-lite \
  --epochs 100 --candidates 40 --parallel 70 --fitness rank_ic
```

`--resume` берёт порт из существующего `.redis_runtime_exp20/redis.conf`, поднимает Redis
(он читает снимок с диска) и передаёт движку `redis.resume=true`. Движок возвращает
зависшие `RUNNING` в очередь, восстанавливает счётчик поколений и состояние MAP-Elites, а
семена заново не грузит:

```
продолжение: контракт совпадает с прошлым (fitness=rank_ic, seeds=alpha_448, lambda=12.4)
[EvolutionEngine] Restored total_generations=3
[MapElitesMultiIsland] Restored generation=4, last_migration=0
Resumed with 706 existing programs
```

Контракт сверяется с `BUILD_INFO.json` прошлой сборки: попытка продолжить прогон с другим
`--fitness`, `--seeds` или λ отклоняется до того, как что-либо запустится. Число эпох,
модель и параллелизм при продолжении менять можно.

Архив переживает аварийное завершение процесса. Redis пишет периодические снимки
(`save 300 100` и `save 60 10000` в генерируемом конфиге), плюс `run_alpha.sh` делает
синхронный снимок сразу после эволюции. Проверено: `kill -9` процессу Redis, перезапуск
из того же конфига, 961 ключ на месте.

### Артефакты прогона

Постобработка (`scripts/postrun_alpha.sh`) запускается автоматически после эволюции и
складывает результат в `experiments/exp_N/`:

| Артефакт | Чем создаётся | Содержание |
|---|---|---|
| `SUMMARY.md`, `exp_meta.json` | `build_experiment.py` | сводка прогона, топ по фитнесу, распределение метрик |
| `all_elites/` | `build_experiment.py` | код, метрики и `insights.md` на каждый фактор архива |
| `plots/evo_children.png`, `plots/metrics_children.png` | `plot_evo_children.py` | динамика фитнеса и метрик по поколениям |
| `stage2_report.{json,md}` | `run_stage2.py` | статистические гейты на VAL 2022-2023, не участвовавшем в эволюции |
| `selection_no_cluster.json` | `run_stage2.py` | список допущенных факторов |
| `champion/` | `run_stage3.py` | библиотека, сравнение сводных моделей, бэктест чемпиона |
| `plots/fig_growth_compare_{full,val}.pdf` | `plot_growth_selected.py` | кривые роста отобранных факторов, с `--open-holdout` добавляется `_test` |

Постобработку можно перезапустить отдельно, например с другим набором гейтов:

```bash
bash scripts/postrun_alpha.sh --exp 20 --fitness rank_ic --redis-port 6400 \
  --contract-dir "$PWD/src/alpha_factors_run/exp20" --wf-test 60 --block-consistency
```

Скрипт идемпотентен: если графики на месте, повторный вызов ничего не пересчитывает.

## Архитектура

### Слои кода

| Слой | Каталог | Роль | Виден ли LLM |
|---|---|---|---|
| Движок | `src/gigaevo_core/` | LLM и MAP-Elites, исполнение кандидатов в DAG, хранилище в Redis. Заморожен как `core-v1`, переносится без правок | нет |
| Слой данных | `src/foundation/` | доступ к панели, партиции, walk-forward, протокол оценки. Импорт этих модулей из кода кандидата запрещён и проверяется статически | нет |
| Домен | `src/alpha_factors/`, `src/factor_research/`, `src/factor_portfolio/` | фитнес и оси MAP-Elites, семена, статистический отбор, симулятор и сводные модели | частично: семена и `task_description.txt` |

Новую логику домена добавляют в `src/alpha_factors/` и в Hydra-конфиги, а не в
`src/gigaevo_core/`.

### Конвейер

```
build_panel.py  ->  эволюция (run.py)  ->  build_experiment.py  ->  run_stage2.py  ->  run_stage3.py
данные и поля ТЗ    фитнес walk-forward    архив из Redis          статтесты (VAL)    чемпион и отбор
```

1. **Панель.** `scripts/build_panel.py` собирает `data/panel/{train,val,test}.parquet`.
2. **Эволюция.** `src/gigaevo_core/run.py` выполняет цикл мутаций, фитнес каждого
   кандидата считает `src/alpha_factors/validate.py`.
3. **Архив.** `scripts/build_experiment.py` выгружает финальный архив из Redis в
   `experiments/exp_N/`.
4. **Статистические фильтры (stage2).** `scripts/run_stage2.py`: удаление дублей по
   структуре кода, проверка на утечку будущей информации, гейты на VAL.
5. **Чемпион (stage3).** `scripts/run_stage3.py`: библиотека, сводная модель, однократный
   прогон на отложенной выборке.

### Контракт задачи

`scripts/build_run_contract.py` собирает каталог `src/alpha_factors_run/<name>` перед
каждым запуском. Семена не копируются: `initial_programs` это символьная ссылка на пул,
выбранный ключом `--seeds`, то есть пул общий для всех прогонов. `context.py` и
`validate.py` берутся из `src/alpha_factors` с проверкой sha256, `helper.py` дополняется
ре-экспортом пуловых операторов (`SIGNEDPOWER`, `SLOPE_T`, `RSQUARE_T` и ещё 15), а
`task_description.txt` и `metrics.yaml` генерируются под выбранный фитнес. Снимки
`src/alpha_factors_exp*` остались от прошлых прогонов и больше не создаются.

### Walk-forward и ключ `--walkforward`

Факторы отбираются на окне длиной `--wf-lookback` дней и применяются на следующих
`--wf-test` днях как тест. Окна идут подряд по всему периоду отбора, и кандидат должен
показывать результат на каждом из них.

```bash
scripts/run_alpha.sh --name exp21 --model google/gemini-3.1-flash-lite \
  --epochs 50 --candidates 40 --parallel 70 --fitness ricir \
  --walkforward --wf-lookback 250 --wf-test 60
```

Ключ влияет на два шага. В фитнесе он задаёт геометрию walk-forward симуляции
(`ALPHA_WF_LOOKBACK`, `ALPHA_WF_TEST`, `ALPHA_WF_STEP`). В отборе он включает
`run_stage2.py --block-consistency`: кандидат допускается, только если доля прибыльных
тест-окон не ниже `ALPHA_BLOCK_POS_MIN` (0.55) и просадка внутри худшего окна не выше
`ALPHA_WORST_BLOCK_MDD` (0.35). На окне отбора 2022-01-03..2023-12-29 (506 торговых дней)
стандартные 30 дней дают 17 окон, `--wf-test 60` даёт девять. Геометрия и число окон
печатаются в шапку `stage2_report.md` и в `stage2_report.json`.

### Отложенная выборка

Данные 2024 года и позже это отложенная выборка ТЗ (п.2). Доступ к
`data/panel/test.parquet` закрыт переменной `ALPHA_PARTITION`: `panel_loader.py` пускает
партицию `test` только при `ALPHA_PARTITION=test`, которую выставляет финальным шагом
лишь `run_stage3.py` без `--skip-holdout`.

Порядок работы с ней: прогон, который пойдёт в отчёт, объявляется заранее (протокол,
режим гейтов и книги фиксируются до старта), результат публикуется в том виде, в каком
получен, без пересмотра порогов после вскрытия. Каждое обращение к данным 2024+
записывается в журнал. История объявленных прогонов и вскрытий:
`docs/history/RUNBOOK.md`.

## Данные

Панель лежит в `data/panel/` тремя parquet-файлами по партициям:

| Файл | Партиция | Период |
|---|---|---|
| `data/panel/train.parquet` | TRAIN | c 2013-03 (прогрев индикаторов) по 2021-12 |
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
отдельно (sha256 в `data/README.md`). `build_panel.py` определяет день фактического
пересчёта цен после сплита (VTBR x5000, GMKN x100), считает полную доходность по формуле
ТЗ и пишет `shares_factor` для симулятора.

### Колонки панели

Кандидату отдаются только столбцы без будущей информации (`src/foundation/panel_loader.py`,
`_EXPOSED_COLUMNS`):

| Столбец | Смысл |
|---|---|
| `close`, `adj_close` | цена закрытия и скорректированная на сплиты и дивиденды |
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

## Конфигурация

### Фитнес-функция

Фитнес выбирается переменной `ALPHA_FITNESS_METRIC` (по умолчанию `calmar`); при запуске
через `run_alpha.sh` её значение берётся из ключа `--fitness`. Логика в
`src/alpha_factors/validate.py`, финальная сборка `out["fitness"]` около строк 498-520.

| `ALPHA_FITNESS_METRIC` | Что оптимизируется |
|---|---|
| `calmar` (по умолчанию) | Calmar walk-forward книги ТЗ |
| `sharpe` | годовой Sharpe над RUONIA |
| `sortino` | Sortino над RUONIA |
| `net_pnl` | накопленный PnL на форвардных окнах walk-forward |
| `rank_ic` | средний RankIC (x100), качество ранжирования |
| `ricir` | годовой RankICIR с повышенным весом свежих периодов минус штраф за оборот |
| `martin` | Martin-ratio надстройки над рынком с повышенным весом свежих периодов минус штраф за оборот |
| `tk_pnl_ulcer` | `net_pnl - λ * Ulcer` форвардных окон; λ задаётся `ALPHA_ULCER_LAMBDA` (по умолчанию 12.4) |
| `tk_martin` | Martin-ratio хвостового сигнала |

Список допустимых значений проверяется на импорте (`_VALID_FITNESS` в `validate.py`):
опечатка в имени метрики останавливает запуск с ошибкой, тихой замены на `calmar` не
происходит.

Как добавить метрику:

1. `src/alpha_factors/validate.py`: добавить имя в множество `_VALID_FITNESS`, посчитать
   значение внутри `validate()` и присвоить его `out["fitness"]` в блоке выбора метрики
   (около строк 507-518).
2. `src/alpha_factors/metrics.yaml`: зарегистрировать ключ метрики (границы, знак,
   `include_in_prompts`), чтобы движок принимал его в архив и, при желании, показывал LLM.
3. Прогнать тесты: `PYTHONPATH=src .venv/bin/python -m pytest tests/`.

Метрика книги считается на walk-forward симуляции (`src/foundation/tz_walkforward.py`),
метрики IC-семейства на резидуальной форвардной доходности. Часть констант (например
`ULCER_LAMBDA` и границы партиций) читается на импорте модуля, поэтому переменные
окружения, которые их меняют, надо ставить до старта процесса.

### Переменные окружения

| Переменная | Значения | Роль |
|---|---|---|
| `OPENAI_API_KEY` | строка | ключ OpenRouter, читается из `.env` |
| `ALPHA_LLM_MODEL` | id модели OpenRouter | какая модель делает мутации, задаётся ключом `--model` |
| `ALPHA_FITNESS_METRIC` | см. таблицу выше | цель эволюции |
| `ALPHA_BOOK` | `long`, `long_short` | режим книги: только длинные позиции со свободными деньгами под RUONIA либо длинные и короткие в равном объёме |
| `ALPHA_ULCER_LAMBDA` | float (по умолчанию 12.4) | вес Ulcer в `tk_pnl_ulcer` |
| `ALPHA_TARGET_MODE` | `market`, `ruonia_excess` | целевая доходность для IC: рыночная либо сверх RUONIA |
| `ALPHA_PARTITION` | `train_val` (по умолчанию), `test` | запрет доступа к отложенной выборке 2024+ на уровне загрузчика данных |
| `ALPHA_WF_LOOKBACK`, `ALPHA_WF_TEST`, `ALPHA_WF_STEP` | int | геометрия окон walk-forward, задаётся ключами `--wf-*` |
| `ALPHA_TRAIN_END`, `ALPHA_VAL_START`, `ALPHA_VAL_END` | даты | границы партиций (значения по умолчанию в `splits.py`) |
| `ALPHA_GATE_START`, `ALPHA_GATE_END` | даты | окно гейтов stage2 |
| `ALPHA_REDIS_PORT`, `ALPHA_REDIS_DB` | int | подключение к Redis |
| `OMP_NUM_THREADS` и однотипные ей | `1` | одна нить на процесс в библиотеках BLAS, иначе при высоком параллелизме DAG потоков запрашивается больше, чем есть ядер |

Полный список читается прямо из `os.environ` в `src/alpha_factors/validate.py`,
`src/foundation/*`, `src/factor_portfolio/tz_sim.py`.

## Разработка

Тесты:

```bash
PYTHONPATH=src .venv/bin/python -m pytest tests/          # весь набор, 578 тестов, ~35 c
PYTHONPATH=src .venv/bin/python -m pytest tests/ -q -x    # остановиться на первом падении
PYTHONPATH=src .venv/bin/python -m pytest tests/test_tz_sim.py -q
```

Набор покрывает инварианты симулятора по пунктам ТЗ, walk-forward, статистические гейты,
проверки на утечку будущей информации и контракт запуска. Автоматической сборки в проекте
нет, тесты запускаются вручную перед коммитом.

Соглашения кода: `from __future__ import annotations` в начале модуля, типы в синтаксисе
PEP 604 и 585 (`list[str]`, `X | None`), поля pydantic-моделей с `Field(description=...)`,
новые стратегии наследуются от существующих ABC (`ParentSelector`, `EliteSelector`,
`ArchiveSelector`). Правила работы с репозиторием и требования к текстам собраны в
`CLAUDE.md`.

Структура репозитория:

| Путь | Что это |
|---|---|
| `src/gigaevo_core/` | движок LLM и MAP-Elites (заморожен `core-v1`), точка входа `run.py` |
| `src/foundation/` | слой данных: `panel_loader.py`, `splits.py`, `eval_protocol.py`, `tz_walkforward.py`, `market_series.py`, `scoring.py` |
| `src/alpha_factors/` | задача для LLM: `validate.py` (фитнес), `metrics.yaml`, `task_description.txt`, `helper.py`, `initial_programs/` (60 семян) |
| `src/alpha_factors_exp{13,14,17,18,19}/`, `src/alpha_factors_tk_*/` | замороженные снимки задачи под прошлые эксперименты |
| `src/factor_research/` | статистический отбор: `dedup.py` (сравнение AST), `leakcheck.py`, `pool.py` (гейты, DSR, PBO), `ic_metrics.py` |
| `src/factor_portfolio/` | `tz_sim.py` (симулятор ТЗ), `combiner.py` (сводные модели), `ls_frictions.py`, `backtest.py`, `report.py` |
| `src/seed_pools/` | пулы семян: `alpha101`, `alpha158`, `alpha191`, `alpha_150`, `alpha_448` |
| `scripts/` | запуск и остановка (`run_alpha.sh`, `postrun_alpha.sh`, `stop_alpha.sh`), подготовка данных (`build_panel.py`, `fetch_*.py`), стадии (`build_experiment.py`, `run_stage2.py`, `run_stage3.py`), диагностика и графики |
| `configs/` | вспомогательные конфиги (`wf_contour.env`); `experiment_factor.yaml` помечен DEPRECATED |
| `data/` | `panel/*.parquet` и `README.md` с sha256 исходника |
| `experiments/` | артефакты прогонов и логи |
| `tests/` | 578 тестов pytest |
| `docs/` | архитектура, отчёты в PDF, `history/` (журнал прогонов), `papers/` |
| `.planning/` | артефакты планирования (PROJECT, ROADMAP, phases) |

## Диагностика

| Сообщение или симптом | Причина | Что делать |
|---|---|---|
| `.env нет (OPENAI_API_KEY для OpenRouter)` | нет файла с ключом | создать `.env` с `OPENAI_API_KEY=...` |
| `redis-server нет: ...` | бинарь Redis берётся из соседнего окружения | проверить `../evolve_strategies/gigaevo_env/bin/redis-server` |
| `tmux не найден ни в PATH` | неинтерактивный shell не подхватывает профиль | `export PATH="$HOME/miniforge3/bin:$PATH"` |
| `experiments/exp_N уже существует` | номер занят, к нему привязаны архив и замок отложенной выборки | взять свободный номер или добавить `--resume` |
| `redis :PORT db0 не пуста (dbsize=...)` | по этому номеру уже есть архив | другой `--name` либо `--resume` |
| `--resume меняет fitness` | продолжение с другой целью испортило бы архив | продолжать с прежними `--fitness`, `--seeds` и λ |
| `нет свободного порта в диапазоне 6400..6499` | остались Redis от прошлых прогонов | погасить лишние: `scripts/stop_alpha.sh --name expN --shutdown` |
| Номер эпохи не растёт, в логе `402` от OpenRouter | кончился баланс OpenRouter | пополнить баланс, затем `--resume` |
| Прогон исчез после `tmux kill-session` | движок не обрабатывает SIGHUP | останавливать через `scripts/stop_alpha.sh` |
| `stage2_report.md` пустой | ни один кандидат не прошёл гейты | посмотреть причины отсева в `stage2_report.json`, при необходимости перезапустить постобработку с другими гейтами |

## Документация

- `docs/ARCHITECTURE.md`: детальная архитектура слоёв и стадий.
- `docs/history/RESULTS.md`, `docs/history/RUNBOOK.md`: журнал прогонов exp_1..exp_16 и
  дисциплина отложенной выборки (архив, под текущий контур не переписывается).
- `docs/factor_evolution_fitness_benchmarks.md`: обзор литературы по фитнесам эволюции.
- `docs/alpha_factors_report.pdf`: методология отбора.
- `docs/stat_tests_audit_2026-07-17.md`: аудит статистических тестов.
- `CLAUDE.md`: правила работы в репозитории, включая запуск длительных задач в tmux.
