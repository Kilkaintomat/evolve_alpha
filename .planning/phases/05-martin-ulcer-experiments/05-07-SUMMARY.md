---
phase: 05-martin-ulcer-experiments
plan: "07"
subsystem: post-processing
status: tooling-complete-execution-deferred
tags: [plots, ic-decay, backtest, topk, redis, matplotlib]
requires:
  - "05-04: контур tk_martin/tk_pnl_ulcer (метрики tk_* в архиве, topk_sim)"
  - "05-06: selection_no_cluster.json + stage2_report.json (для карточек тестов; инструменты имеют фолбэк)"
provides:
  - "scripts/plot_epoch_metrics.py — порт конвенции по-эпоховых графиков (redis :6392, epoch = metadata.iteration)"
  - "scripts/tk_postproc.py — общая библиотека пост-обработки (отбор факторов, exec-паттерн, стиль фигур)"
  - "scripts/plot_ic_decay.py — IC decay с полосами Ньюи-Уэста + фигуры устойчивости"
  - "scripts/plot_tk_backtest.py — фигуры бэктеста top-10 + metrics_fit_select.{json,md}"
affects:
  - "05-07 (продолжение): генерация фигур после завершения прогонов 50/50"
tech-stack:
  added: []
  patterns:
    - "инъекция redis-клиента для тестируемости (fakeredis)"
    - "setdefault режима таргета в main(), не на импорте — импорт из тестов не мутирует окружение"
key-files:
  created:
    - scripts/plot_epoch_metrics.py
    - scripts/tk_postproc.py
    - scripts/plot_ic_decay.py
    - scripts/plot_tk_backtest.py
    - tests/test_plot_epoch_metrics.py
    - tests/test_tk_postproc.py
    - tests/test_plot_ic_decay.py
    - tests/test_plot_tk_backtest.py
  modified: []
decisions:
  - "Панель «компаунд train+val» эталона заменена на «PnL fit, %» (в контуре top-k фитнес только на fit-спане; отступление предзаписано в плане)"
  - "Средняя доля кэша в таблице метрик заменена на среднее число позиций (симулятор её не выводит; менять topk_sim запрещено)"
  - "Полосы IC decay — 95-процентный интервал по Ньюи-Уэсту (ширина окна pool.nw_lags_for), не наивный std/sqrt(T)"
metrics:
  duration: "~35 минут"
  completed: "2026-07-17"
  tests: "69 новых, все зелёные; полный набор репо 332 passed / 8 skipped — без регрессий"
---

# Phase 5 Plan 07: Пакет пост-обработки exp_15/exp_16 — инструменты Summary

**One-liner:** Три инструмента пост-обработки контура top-k (по-эпоховые графики из redis по metadata.iteration, IC decay с полосами Ньюи-Уэста и карточками stage-2, бэктест top-10 против RUONIA на fit/select) + 69 юнит-тестов на синтетике; генерация фигур отложена до завершения прогонов 50/50.

## Что сделано (объём этого прогона — инструменты, по указанию оркестратора)

### 1. scripts/plot_epoch_metrics.py (порт конвенции 2026-07-06)

- Источник: redis 127.0.0.1:6392 (exp_15 = db 11, exp_16 = db 12), паттерн
  build_experiment.load_programs; эпоха = `int(metadata.iteration)` (штамп движка
  mutation.py:80 = metrics.total_generations, сиды = 0).
- Валидность кандидата: fitness существует, конечен, > −10+eps, is_valid == 1;
  носители сентинелов исключены из лучшего/среднего, но входят в знаменатель
  панели «доля валидных кандидатов эпохи». Значения метрик приводятся к float
  (FetchMetrics может хранить строки).
- fitness_by_epoch.png: лучший + средний по валидным; без подписей точек.
- metrics_by_epoch.png 3×3: PnL fit % (главная), Sharpe (избыток над RUONIA),
  Calmar, MDD %, Ulcer index (tk_ulcer), Martin ratio (tk_martin), RankIC,
  coverage, доля валидных кандидатов эпохи; grid alpha=0.3, dpi 110.
- Фолбэк `--archive experiments/exp_N`: допустим только если metadata.json
  содержит iteration, иначе явная ошибка «нужен redis-источник».
- `--limit` для щадящих смоуков рядом с живой эволюцией.

### 2. scripts/tk_postproc.py (общая библиотека)

- `load_selected_factors`: selection_no_cluster.json (library → admitted; строки
  или словари, полные uuid или короткие id); при отсутствии/пустоте — топ-N
  архива по фитнесу с пометкой «research-only: статистические гейты не пройдены»
  во всех заголовках (решение 05-06).
- `factor_wide`: exec-паттерн run_stage2._entrypoint (compile → entrypoint(panel)).
- Карточки stage-2 (`load_stage2`, `stage2_row_for`), границы выборок
  FIT_SPAN=2014-01-01..2019-12-31 / SELECT_SPAN=2020-01-01..2023-12-31,
  домашний стиль фигур make_figs_results (PT Serif из docs/report_src2/fonts,
  палитра COLORS, INK/GREY).

### 3. scripts/plot_ic_decay.py

- ic_decay_<sid>.png: RankIC по горизонтам (1,2,3,5,10,20,40), кривые fit и
  select, 95-процентные полосы Ньюи-Уэста (ядро Бартлетта, ширина окна
  pool.nw_lags_for — та же, что в stage-2), нулевая горизонталь.
- stability_<sid>.png: годовые средние RankIC столбцами (цвет по знаку),
  скользящее 63-дневное среднее с границей выборок, карточка тестов stage-2
  полными словами (t-статистика Ньюи-Уэста, Deflated Sharpe, доля лет со знаком
  большинства, доля положительных скользящих окон, ранговая автокорреляция,
  вердикты гейта и проверки на утечку); при отсутствии отчёта — явная заглушка
  «отчёт stage-2 недоступен».
- ic_decay_all.png: сводные fit-кривые; PBO пула (CSCV) в подписи.
- Дневные IC 2014-2023 склеиваются из train- и val-панелей срезами по границам
  выборок — прогревные даты val-панели в статистику не попадают.
- Таргет — доходность сверх RUONIA: ALPHA_TARGET_MODE=ruonia_excess ставится
  setdefault-ом в main() (импорт модуля окружение не меняет).

### 4. scripts/plot_tk_backtest.py

- Книга long-only top-10/drop-1 (factor_portfolio.topk_sim.simulate_topk_dropout,
  механика qlib, комиссия 3 б.п. обе стороны, равные доли при покупке, кэш без
  ставки) на двух выборках: fit — load_panel("train", include_warmup=True),
  старт 2014-01-01; select — load_panel("val", include_warmup=True) (прогрев —
  хвост train, прошлое), старт 2020-01-01.
- backtest_fit.pdf / backtest_select.pdf: кривые роста всех факторов против
  компаундированной RUONIA, лог-шкала, стиль fig_growth_exp14.
- backtest_<sid>.png: рост капитала + просадка (2×2, fit и select).
- metrics_fit_select.json/md: по фактору и выборке — PnL, CAGR, Sharpe и Sortino
  на избытке над RUONIA, Calmar, MDD, Ulcer, Martin, оборот, замены, среднее
  число позиций, комиссии, дни; строка RUONIA-бенчмарка по каждой выборке.

### 5. Тесты (69, синтетика, без панели данных)

| Файл | Тестов | Покрытие |
|------|--------|----------|
| tests/test_plot_epoch_metrics.py | 22 | валидность/сентинелы, iteration, строки-метрики, fakeredis-загрузка, limit, архив-фолбэк и ошибка без iteration, рендер двух PNG |
| tests/test_tk_postproc.py | 20 | отбор из selection (dict/строки/uuid), research-only фолбэк по фитнесу, карточки stage-2, exec-паттерн, границы выборок, замки исходников + языковые правила |
| tests/test_plot_ic_decay.py | 15 | полосы Ньюи-Уэста (шире наивных на AR(1)), RankIC(h=1)=1 на факторе-предсказателе, срез по выборке, склейка без прогрева, все фигуры пишутся, карточка без stage-2, импорт не мутирует окружение |
| tests/test_plot_tk_backtest.py | 12 | метрики конечны, sim_start, PnL=equity−1, начисление RUONIA (~7.5%), таблицы json/md + строка бенчмарка, research-only флаг, фигуры пишутся, языковые правила |

Полный набор репозитория: 332 passed / 8 skipped (test_seed_pools.py исключён из
прогона — тяжёлый и не связан с изменениями; новые файлы его не задевают).

### 6. Смоук против живого redis (разрешён оркестратором, только чтение)

`--redis-db 11 --limit 120` → эпохи 0..45 корректно распознаны из
metadata.iteration, 93/120 кандидатов валидны, все панели заполнены реальными
tk-метриками; вывод в scratchpad, experiments/ не тронут.

## Как запустить после завершения прогонов (50/50)

Из корня репозитория (после build_experiment/stage2/selection 05-06; при
отсутствии selection_no_cluster.json инструменты возьмут топ-5 архива по
фитнесу с пометкой research-only):

```bash
PYTHONPATH=src .venv/bin/python scripts/plot_epoch_metrics.py --redis-db 11 --out experiments/exp_15/plots --name exp15
PYTHONPATH=src .venv/bin/python scripts/plot_epoch_metrics.py --redis-db 12 --out experiments/exp_16/plots --name exp16
PYTHONPATH=src .venv/bin/python scripts/plot_ic_decay.py --exp 15
PYTHONPATH=src .venv/bin/python scripts/plot_ic_decay.py --exp 16
PYTHONPATH=src .venv/bin/python scripts/plot_tk_backtest.py --exp 15
PYTHONPATH=src .venv/bin/python scripts/plot_tk_backtest.py --exp 16
```

## Deviations from Plan

### Scope / порядок исполнения

**1. [Указание оркестратора] Генерация фигур отложена**
- Прогоны exp_15/exp_16 были живы на момент запуска (эпоха ~45/50); объём этого
  прогона — только инструменты и юнит-тесты. Verify-гейты плана (EVO_PLOTS_OK,
  IC_STAB_OK, BACKTEST_PKG_OK) не исполнялись — артефакты experiments/exp_1{5,6}/plots
  ещё не создаются. Замещающая верификация: 69 юнит-тестов + read-only смоук по db11.
- Требования POST-01/POST-03/POST-04 НЕ закрыты этим прогоном; закроются после
  генерации фигур.

**2. [Указание оркестратора] Имена файлов**
- Вместо одного scripts/plot_exp15_16_results.py (план) созданы
  scripts/plot_ic_decay.py + scripts/plot_tk_backtest.py + общая библиотека
  scripts/tk_postproc.py. Греп-замки Task 3 (нет load_panel("test…"), нет
  переменной замка партиции) применены ко всем трём модулям и закреплены
  юнит-тестами (tests/test_tk_postproc.py::TestSourceLocks).

**3. Фактические redis db**
- В тексте плана фигурируют `--redis-db 15/16`; фактические db живых прогонов —
  11 (exp_15) и 12 (exp_16) на порту 6392 (scripts/launch_exp15_16.sh).
  Команды запуска задокументированы с фактическими db.

### Предзаписанные в плане

**4. Панель «компаунд train+val» эталона неприменима**
- Фитнес контура считается только на fit-спане; главная панель — PnL fit %.
  Зафиксировано в докстринге порта (требование Task 1).

### Auto-fixed / инженерные

**5. [Rule 2 - корректность таблицы] Средняя доля кэша → среднее число позиций**
- simulate_topk_dropout не выводит серию кэша, менять его запрещено жёсткими
  ограничениями; в metrics_fit_select.{json,md} вместо доли кэша приводится
  mean_n_held с явной оговоркой в шапке таблицы и в json.note.

**6. [Rule 1 - гигиена окружения] setdefault режима таргета перенесён в main()**
- План требовал setdefault в начале скрипта; на уровне модуля это мутирует
  окружение любого импортёра (включая pytest-процесс с чужими тестами режимов).
  Перенос в main() функционально эквивалентен для CLI и закреплён тестом
  TestEnvironmentDiscipline.

## Threat model plana — статус

- T-05-16 (чтение TEST-партиции): греп-гейты пройдены (NO_TEST_PANEL_OK,
  NO_PARTITION_VAR_OK) и закреплены юнит-тестами; панели только train/val.
- T-05-17 (воспроизводимость): все фигуры генерируются скриптами репозитория,
  источники данных описаны в докстрингах.

## Known Stubs

Нет. Research-only фолбэк отбора факторов — задокументированное поведение
(решение 05-06), а не заглушка: он помечает заголовки всех фигур и таблиц.

## Self-Check: PASSED

- scripts/plot_epoch_metrics.py — FOUND
- scripts/tk_postproc.py — FOUND
- scripts/plot_ic_decay.py — FOUND
- scripts/plot_tk_backtest.py — FOUND
- tests/test_plot_epoch_metrics.py — FOUND
- tests/test_tk_postproc.py — FOUND
- tests/test_plot_ic_decay.py — FOUND
- tests/test_plot_tk_backtest.py — FOUND
- commit 90e3207 — FOUND
- commit 5189784 — FOUND
- commit ea4942d — FOUND
