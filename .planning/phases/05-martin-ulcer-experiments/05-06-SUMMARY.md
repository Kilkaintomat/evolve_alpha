---
phase: 05-martin-ulcer-experiments
plan: 06
subsystem: research-pipeline
tags: [stage2, stage3, no-cluster, topk-dropout, dsr, pbo, ruonia-excess, selection]

# Dependency graph
requires:
  - phase: 05-01 (tk contour)
    provides: simulate_topk_dropout, alpha_factors_tk_martin/tk_ulcer problem snapshots
  - phase: 05-02 (stat-tests audit)
    provides: "action items: ALPHA_STAGE2_BOOK switch (item 1-2, 4), keep stage-2 clustering as trial counters (item 3), target_mode docstring (item 5)"
  - phase: 05-03/orchestrator (launch + supervision)
    provides: exp_15/exp_16 runs 50/50, redis :6392 db11/db12, archives exported to experiments/exp_15 (55 elites) and exp_16 (78 elites)
provides:
  - "run_stage3.py --no-cluster: библиотека без кластеризации (identity-кластеры, порядок по V1-критерию, кап --max-lib); дефолтный путь cluster_library нетронут"
  - "ALPHA_STAGE2_BOOK=tz|topk (default tz): книжный слой stage-2 V1 на top-k/drop-1 симуляторе контура (src/factor_portfolio/stage2_book.py)"
  - "ALPHA_HELPER_DIR: разрешение `from helper import *` против снапшота контура (SLOPE_T/RSQUARE_T из seed_pools)"
  - "stage2-отчёты exp_15/16 в трёх режимах: relaxed(topk) [рабочий], paper_strict(topk), relaxed(tz) [сравнение рассинхрона книг]"
  - "experiments/exp_{15,16}/selection_no_cluster.json — отбор без кластеризации с tk-метриками"
  - "experiments/exp_{15,16}/champion/research_metrics.json + daily_*.csv (--skip-holdout)"
affects: [05-07 (report/figures), stage2-selection, любые будущие контуры на topk-книге]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "env-переключатель книжного слоя stage-2, читается на вызове (не на импорте)"
    - "identity-кластеризация как обход cluster_library при сохранении counters множественности в stage-2"
    - "ALPHA_HELPER_DIR: приоритетный sys.path-вход для helper-снапшотов контуров"

key-files:
  created:
    - src/factor_portfolio/stage2_book.py
    - tests/test_stage2_book.py
    - tests/test_selection_no_cluster.py
    - experiments/exp_15/selection_no_cluster.json (gitignored artifact)
    - experiments/exp_16/selection_no_cluster.json (gitignored artifact)
    - experiments/exp_{15,16}/stage2_report{,_topk_relaxed,_strict,_tzbook_relaxed}.{json,md} (gitignored artifacts)
    - experiments/exp_{15,16}/champion/research_metrics.json (gitignored artifact)
  modified:
    - scripts/run_stage3.py
    - scripts/run_stage2.py
    - src/foundation/market_series.py

key-decisions:
  - "Рабочий книжный слой stage-2 для exp_15/16 — topk (ALPHA_STAGE2_BOOK=topk): допуск оценивается на монетизации, которой измерялся фитнес (аудит 05-02, вердикт 7, вариант (б)); дефолт переключателя tz — поведение прежних контуров байт-в-байт"
  - "Книга stage-3 (серии библиотеки, гонка комбайнеров, карточка чемпиона) остаётся tz walk-forward: аудит 05-02 ограничил перевод книг областью stage-2; зафиксировано как осознанное решение"
  - "cash_frac=0 в адаптере topk-книги (документированное допущение полной инвестированности; погрешность — резерв 3 б.п. в день покупки; вариант аудита item 2)"
  - "Кластеризация ВНУТРИ stage-2 сохранена (n_trials_dsr=число кластеров, PBO по медоидам) — это счётчики испытаний, не отбор (audit item 3)"
  - "paper_strict прогнан на topk-книге: абсолютные пороги DSR>=0.95/PBO<0.5 осмысленны только на разворачиваемой книге"

patterns-established:
  - "Book-layer switch: stage-2 книги строятся через duck-type результат (daily+metrics), tz и topk взаимозаменяемы для selection_series"
  - "Контурные helper-снапшоты подключаются через ALPHA_HELPER_DIR, не правкой базового helper.py"

requirements-completed: [RUN-01, POST-02]

# Metrics
duration: 30min
completed: 2026-07-17
---

# Phase 5 Plan 06: Selection without clustering + stage-2 book switch Summary

**Отбор факторов exp_15/16 без кластеризации (16 и 25 факторов) через новый флаг --no-cluster, stage-2 гейты на top-k книге контура через новый env ALPHA_STAGE2_BOOK, PBO pass у обоих (0.182 / 0.424), холдаут 2024+ не вскрыт**

## Performance

- **Duration:** ~30 min (исполнитель 05-06); прогоны эволюции завершены до старта плана
- **Started:** 2026-07-17T05:46:04Z
- **Completed:** 2026-07-17T06:30:00Z
- **Tasks:** 3
- **Files modified:** 7 (код+тесты; артефакты экспериментов — вне git по .gitignore)

## Прогоны (Task 1 — RUN-01)

- Оба прогона завершены 50/50 эпох: последняя запись `epoch=50 done`, `[SteadyState] Stopped`, PID мертвы. exp_15 (tk_martin) финиш 08:29:23, exp_16 (tk_pnl_ulcer, λ=12.4) финиш 08:32:17 (локальное время пода).
- Хроника: запуск 07:34:30 (оба), сегмент 1 закончился 07:53:50 (координированная остановка обоих процессов, Duration 1160 s), супервизор перезапустил прогоны с redis.resume=true (watchdog рестартован 08:02:20); сегмент 2 довёл до 50/50 (2101 s / 2275 s). Один резюм на эксперимент, невосстановленных инцидентов нет; watchdog зафиксировал `ALL-DONE: exp_15=51 exp_16=51` в 08:32:20. Надзор выполнял оркестратор фазы; в объём этого исполнителя вошла проверка маркеров завершения.
- Архивы: experiments/exp_15/all_elites — 55 элит, exp_16 — 78 элит (это терминальный MAP-архив; полное число испытаний в exp_meta: 1310 / 1328 программ). Ожидание плана «>100 папок (158 сидов + элиты)» не подтвердилось: build_experiment выгружает архив, а не пул сидов — зафиксировано как фактическое поведение.
- postrun_exp15/16.sh из 05-03 НЕ существовали (создан только watchdog_exp1516.sh) — stage-2/stage-3 выполнены вручную этим исполнителем с env лаунчера (ALPHA_TARGET_MODE=ruonia_excess, ALPHA_BOOK=long, OMP=1); журнал шагов — experiments/logs/exp_{15,16}_postrun.log с маркером `[postrun] DONE`.
- Redis :6392 жив и не тронут (READ-ONLY ping: db11=1616 ключей, db12=1634) — нужен 05-07 для по-эпоховых графиков.

## Stage-2 (RUONIA-excess, criterion=calmar, гейты relaxed по умолчанию)

Все прогоны stage-2/3 шли с `ALPHA_TARGET_MODE=ruonia_excess` (в логах `target=ruonia_excess`) и `ALPHA_HELPER_DIR` на снапшот контура. ALPHA_PARTITION не выставлялся нигде; все stage-3 вызовы со `--skip-holdout`.

| exp | режим | книга V1 | candidates | admitted | PBO medoids | PBO full | corr-clusters (DSR n) |
|-----|-------|----------|-----------:|---------:|------------:|---------:|----------------------:|
| 15 | research_relaxed (рабочий) | topk | 54 | **16** | **0.182** pass | 0.200 | 32 |
| 15 | paper_strict (справочный) | topk | 54 | **4** | 0.182 pass | 0.200 | 32 |
| 15 | research_relaxed (сравнение) | tz | 54 | 16 | 0.490 pass (гранично) | 0.489 | 27 |
| 16 | research_relaxed (рабочий) | topk | 75 | **25** | **0.424** pass | 0.408 | 36 |
| 16 | paper_strict (справочный) | topk | 75 | **6** | 0.424 pass | 0.408 | 36 |
| 16 | research_relaxed (сравнение) | tz | 75 | 25 | 0.400 pass | 0.456 | 27 |

- Составы relaxed-допуска на tz- и topk-книге СОВПАЛИ (16∩16, 25∩25): допуск определяют IC-гейты (NW t, FDR, стабильность), инвариантные к книге. Рассинхрон книг проявился в PBO (exp_15: 0.490 на tz против 0.182 на topk — tz-книга с тюнером top_k почти на грани провала гейта) и в счётчике испытаний DSR (27 кластеров tz против 32/36 topk).
- paper_strict admitted: exp_15 — 6b0aae84, d449e400, 7a1af7f2, 47b7fca1; exp_16 — 9515c3be, 9198e191, c44fe834, f64a0daf, 00f05f38, e2a83893 (числа для отчёта 05-07).
- Рабочие файлы: stage2_report.{json,md} = relaxed(topk); строгий и tz-варианты сохранены рядом (stage2_report_strict.*, stage2_report_tzbook_relaxed.*, бэкап stage2_report_topk_relaxed.*).

## Stage-3 без кластеризации (Task 3 — POST-02)

Вызов: `run_stage3.py --exp N --no-cluster --skip-holdout --book long_only` (маркер в логах: `clustering BYPASSED (--no-cluster): N candidates admitted as-is`). Гейты допуска и AST/value-дедуп сохранены выше по конвейеру; кластеризация внутри stage-2 (счётчики множественности) сохранена (audit item 3).

- exp_15 (tk_martin): библиотека = все 16 допущенных, порядок по calmar V1. Комбайнер: ic_blend_rolling (V2 calmar +13.82). Research-карточка 2014-2023 (close): calmar +0.68, sharpe +0.87, net_pnl +1105.7%, MDD 41.3%.
- exp_16 (tk_pnl_ulcer): библиотека = все 25 допущенных. Комбайнер: ic_blend_rolling (V2 calmar +12.76). Research-карточка (close): calmar +0.64, sharpe +0.91, net_pnl +1272.2%, MDD 47.0%.
- Артефакты: experiments/exp_N/selection_no_cluster.json (admitted, library с fitness/tk_martin/tk_ulcer/tk_cagr/net_pnl fit-спана + calmar_val/pnl_val/t_NW/DSR по V1), champion/research_metrics.json (ключ "library"; имени champion/library.json в коде stage-3 нет — must-have плана закрыт фактическим именем файла), champion/daily_*.csv, логи exp_N_stage3_nocluster.log.
- Топ-3 по V1-calmar: exp_15 — 7a1af7f2 (tk_martin 4.48, ulcer 0.052, pnl_fit +448%), 6b0aae84 (6.21, 0.044, +551%), 47b7fca1 (4.14, 0.057, +462%); exp_16 — 00f05f38 (tk_martin 3.76, ulcer 0.067, +495%), 9515c3be (7.83, 0.043, +751%), c44fe834 (5.98, 0.055, +727%).

## Решение по книге stage-2/3 (audit 05-02)

Аудит выбрал вариант (б): аддитивный переключатель книги **stage-2**. Реализован как `ALPHA_STAGE2_BOOK=tz|topk` (default tz — прежние контуры без изменений); для exp_15/16 рабочие отчёты построены на topk-книге. Адаптер (src/factor_portfolio/stage2_book.py) отдаёт daily-фрейм {ret, cash_frac=0.0 — документированная полная инвестированность} и карточку метрик top-k книги; двойного T+1-лага нет (симулятор сдвигает балл сам; закреплено тестом prefix-causality). Книга **stage-3** (серии формирования библиотеки, гонка комбайнеров, карточка чемпиона) осталась tz walk-forward — аудит ограничил перевод областью stage-2; это осознанное решение, зафиксированное здесь.

## Task Commits

1. **Task 2 (TDD RED):** `087f420` — test(05-06): failing tests for --no-cluster and ALPHA_STAGE2_BOOK
2. **Task 2 (TDD GREEN):** `3de8721` — feat(05-06): --no-cluster stage-3 selection and ALPHA_STAGE2_BOOK switch
3. **Task 3 (deviation fix):** `cf911e0` — fix(05-06): ALPHA_HELPER_DIR override for contour helper resolution

Task 1 — только верификация/прогоны, без изменений репозитория (артефакты экспериментов игнорируются git: правило `experiments/exp_*/*`).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Кандидаты контура падали на ImportError helper-операторов**
- **Found during:** Task 3 (первый прогон stage-2)
- **Issue:** run_stage2/run_stage3 жёстко вставляют src/alpha_factors в sys.path; архив exp_15/16 эволюционировал против снапшотов alpha_factors_tk_* c расширенным helper (реэкспорт seed_pools: SLOPE_T, RSQUARE_T и др.). 4/55 (exp_15) и 16/78 (exp_16) кандидатов молча выпадали из гейтов с ImportError.
- **Fix:** env ALPHA_HELPER_DIR (unset = поведение без изменений) вставляет каталог снапшота ПЕРЕД дефолтом; helper снапшота — чистое надмножество базового. Оба stage-прогона перезапущены с фиксом: errors=0, exp_16 допуск вырос с 24 до 25 (добавился b88d8eda).
- **Files modified:** scripts/run_stage2.py, scripts/run_stage3.py, tests/test_selection_no_cluster.py (регрессионный тест приоритета sys.path)
- **Verification:** stage-2 rerun errors=0 по обоим exp; 423 passed
- **Committed in:** cf911e0

### Отклонения процесса (без изменения кода)

**2. postrun_exp15/16.sh не существовали.** План (interfaces) полагал, что 05-03 создал их; фактически создан только watchdog. Stage-2/3 выполнены вручную с env лаунчера, журнал в exp_N_postrun.log с маркером `[postrun] DONE` (авторизовано планом: Task 1 шаг 4 «перезапустить соответствующий шаг вручную теми же env»).

**3. Надзор Task 1 выполнен оркестратором до спавна исполнителя** (watchdog ALL-DONE 08:32:20, один восстановленный рестарт на эксперимент в 07:53) — не дублировался; выполнена только верификация маркеров.

**4. Рабочая книга stage-2 = topk, а не дефолтная tz.** Дефолт переключателя — tz (совместимость), но рабочие отчёты контура построены с ALPHA_STAGE2_BOOK=topk по прямому указанию аудита 05-02 (вердикт 7: «допуск должен оцениваться на той монетизации, которая будет развёрнута и которой измерялся фитнес»). tz-книга прогнана как справочное сравнение (артефакт stage2_report_tzbook_relaxed.*).

**5. Порядок задач: Task 2 (код) выполнен до stage-2 шага Task 1** — переключатель книги должен существовать до построения рабочих отчётов. На результаты не влияет.

**6. Артефакты пишутся в worktree** (experiments/exp_{15,16}/, experiments/logs/) по указанию оркестратора; всё содержимое experiments/exp_*/ игнорируется git — перенос артефактов в основной репозиторий выполняет оркестратор при мерже. Входы (all_elites, exp_meta.json, data/raw/shares.csv) подключены symlink-ами на основной репозиторий (симлинки в коммиты не входят).

---

**Total deviations:** 1 auto-fixed (Rule 1) + 5 процессных
**Impact on plan:** фикс helper обязателен для честности гейтов (20% архива exp_16 выпадало из допуска по инфраструктурной причине); процессные отклонения — адаптация к фактическому состоянию (без postrun-скриптов, завершённые прогоны, worktree-изоляция). Скоуп не расширялся.

## Issues Encountered

- Маркер `[postrun] DONE` изначально писался с таймстемпом внутри скобок и не матчился verify-грепом — дописан точный формат.
- `echo ===` в zsh интерпретируется как поиск команды (=cmd) — в скриптах проверок использованы кавычки.

## Self-Check: PASSED

- experiments/exp_15/selection_no_cluster.json — FOUND (worktree)
- experiments/exp_16/selection_no_cluster.json — FOUND (worktree)
- experiments/exp_{15,16}/stage2_report.json + _strict + _tzbook_relaxed — FOUND (worktree)
- experiments/exp_{15,16}/champion/research_metrics.json — FOUND (worktree)
- src/factor_portfolio/stage2_book.py — FOUND
- commits 087f420, 3de8721, cf911e0 — FOUND
- `git diff --quiet -- src/gigaevo_core/gigaevo src/factor_portfolio/tz_sim.py src/alpha_factors/helper.py` — пусто (frozen нетронуты); topk_sim.py нетронут
- RUNS_COMPLETE, FLAG_OK, SELECTION_OK — все три verify-гейта пройдены
- Redis :6392 ping=True (db11=1616, db12=1634 ключей), данные не менялись
- Тесты: 423 passed, 8 skipped (полный прогон)

## Next Phase Readiness

- 05-07 (отчёт/графики): selection_no_cluster.json обоих exp готовы (16 и 25 факторов с tk-метриками); strict-числа для отчёта: 4 и 6 допущенных; PBO/DSR на topk-книге; redis :6392 жив для по-эпоховых графиков.
- Для честных сравнений в 05-07: stage-2 книги переключаются env-ом; tz-вариант отчётов сохранён рядом.
- Холдаут 2024+ не вскрыт: единственный evidentiary-замер остаётся за пользователем.

---
*Phase: 05-martin-ulcer-experiments*
*Completed: 2026-07-17*
