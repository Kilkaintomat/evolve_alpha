---
gsd_state_version: 1.0
milestone: v1.0
milestone_name: milestone
status: executing
stopped_at: "05-06 complete: отбор без кластеризации exp_15 (16) / exp_16 (25), stage-2 на topk-книге; фигуры 05-07 может генерировать оркестратор"
last_updated: "2026-07-28T11:20:00.000Z"
last_activity: "2026-07-28 -- quick 260728-j5d: единый лаунчер run_alpha.sh + контракт прогона из общего пула альфа-факторов (3 коммита, 547 passed / 2 skipped)"
progress:
  total_phases: 5
  completed_phases: 1
  total_plans: 16
  completed_plans: 10
  percent: 20
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-07-17)

**Core value:** Больше разнообразных и качественных мутаций за тот же бюджет LLM/CPU без слома сравнимости с exp11/12
**Current focus:** Phase 5 — Эксперименты Martin ratio и net_pnl − λ·Ulcer (планирование → реализация → запуск → надзор до завершения); Phase 4 — 04-05 валидация 450 формул в фоне

## Current Position

Phase: 5 (Эксперименты Martin/Ulcer) — EXECUTING (exp_15/16 завершены 50/50, отбор без кластеризации выполнен); Phase 4 — 4/5 (04-05 executing); Phase 1 — Complete 2026-07-17 (01-03/01-04 отменены пользователем)
Plan: 05-06 complete (RUN-01 + POST-02 закрыты: --no-cluster, ALPHA_STAGE2_BOOK, отбор 16/25 факторов); остаётся 05-07 (фигуры/отчёт)
Status: Executing Phase 5
Last activity: 2026-07-28 -- quick 260728-j5d: единый лаунчер run_alpha.sh + контракт прогона из общего пула альфа-факторов (3 коммита, 547 passed / 2 skipped); позиция фазы 5 не менялась

Progress: [██████░░░░] 63%

## Performance Metrics

**Velocity:**

- Total plans completed: 0
- Average duration: —
- Total execution time: 0.0 hours

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| - | - | - | - |

**Recent Trend:**

- Last 5 plans: —
- Trend: —

*Updated after each plan completion*
| Phase 05 P02 | 14min | 2 tasks | 2 files |
| Phase 05 P07 | 20m (tooling pass) | 3 tasks | 8 files |
| Phase 05 P06 | 30min | 3 tasks | 7 files |

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
Recent decisions affecting current work:

- [Phase 1]: Отдельный конфиг `factor_3d_roles` вместо правки `factor_3d` — резюмы и сравнимость exp11/12 дороже удобства дефолта
- [Phase 1]: Роли родителей по схеме ShinkaEvolve / DeepMind AlphaEvolve — реакция на монополию семьи residual-momentum (~90% мутаций в exp_9)
- [Phase 1]: Гейт фазы = корректность + смоук-метрики разнообразия, без полного A/B (полный A/B дорог и зависит от бюджета OpenRouter)
- [Phase 1]: 2026-07-17 закрыта на объёме 01-01+01-02 — пользователь снял смоук-верификацию разнообразия (01-03/01-04 отменены, «верим без проверки»)
- [Phase 5]: бэктест экспериментов = механика qlib TopkDropoutStrategy (равная доля на входе без выравнивания, рециклинг выручки, кэш-резерв только под комиссию, 3bp обе стороны, RUONIA-бенчмарк, кэш не паркуется); λ в net_pnl−λ·Ulcer — лёгкий штраф ~20-30% вклада pnl, калибровка на сидах; холдаут 2024+ закрыт
- [Phase 5]: пользователь 2026-07-17 требует довести оба эксперимента до завершения под надзором (проверки хода, исправление сбоев, резюмы)
- [Phase ?]: 05-02 аудит: книга stage-2 — рекомендован аддитивный env-переключатель на top-k книгу (вариант б), реализация в 05-06; дефолт tz не меняется
- [Phase ?]: 05-02 аудит: дефектов pool.py не найдено — отклонения от первоисточников (делитель T-l в NW, нормировка ранга в CSCV) задокументированы как ограничения, код не менялся
- [Phase ?]: 05-02 аудит: кросс-секционный Pearson-IC инвариантен к ruonia_excess, вопреки ожиданию плана — сдвигаются только статистики уровня; закреплено тестом
- [Phase 05]: 05-07: панель компаунд train+val эталона заменена на PnL fit % (фитнес tk-контура только на fit-спане); полосы IC decay по Ньюи-Уэсту с окном pool.nw_lags_for
- [Phase 05]: 05-07: plot_exp15_16_results.py разделён на plot_ic_decay.py + plot_tk_backtest.py + tk_postproc.py (директива оркестратора); греп-замки и языковые правила закреплены юнит-тестами
- [Phase 05]: 05-06: рабочая книга stage-2 exp_15/16 = topk (ALPHA_STAGE2_BOOK=topk, дефолт tz байт-в-байт); книга stage-3 остаётся tz walk-forward (аудит ограничил перевод областью stage-2)
- [Phase 05]: 05-06: отбор без кластеризации через run_stage3 --no-cluster (identity-кластеры); кластеризация ВНУТРИ stage-2 сохранена как счётчики испытаний DSR/PBO (audit item 3)
- [Phase 05]: 05-06: ALPHA_HELPER_DIR — stage-2/3 резолвят helper против снапшота контура (фикс ImportError SLOPE_T/RSQUARE_T; 20% архива exp_16 возвращено в гейты)

### Pending Todos

None yet.

### Blockers/Concerns

- Счётчик требований в REQUIREMENTS.md был заявлен как «10 v1», фактически размечено 13 (SEL 5 + MUT 3 + MEM 3 + VER 2). Coverage исправлен на 13/13 при создании роадмапа.

## Quick Tasks Completed

| Quick ID | Task | Completed | Commits |
|----------|------|-----------|---------|
| 260728-ij3 | Обрезанные результаты стадий больше не засчитываются как попадание в кэш DAG: `AddContext` перевыполняется при эпох-рефреше, sentinel-метрики не затирают метрики принятых элит | 2026-07-28 | 75af20c, f846827, ab5920d |
| 260728-j5d | Контракт прогона собирается на запуске из `src/alpha_factors` и пула альфа-факторов (`scripts/build_run_contract.py`, helper с ре-экспортом 18 пуловых операторов), один вход `scripts/run_alpha.sh` (контракт, redis, эволюция в tmux, постран), холдаут закрыт по умолчанию | 2026-07-28 | 6629388, 090ddcc, 0643f6f |
| (без GSD) | Гейт устойчивости по тест-окнам на topk-книге: `topk_v1_book` отдаёт `blocks` + `block_pos_frac`/`worst_block_mdd`, флаг `run_stage2 --block-consistency` включает жёсткий гейт при любом пресете, `run_alpha.sh --walkforward` его пробрасывает | 2026-07-28 | 11780ad |
| (без GSD) | Ключи `--walkforward` / `--wf-lookback` / `--wf-test` отключены в лончере после замера: смена геометрии сохраняет порядок кандидатов (Spearman +0.81..+0.92), но сдвигает уровень метрик, а гейт по тест-окнам на отборе 2022-2023 решается окном 2022-01-03..2022-03-29 (все 194 кандидата exp_20 берут там худшую просадку; порог 0.35 пропускает 3, порог 0.55 пропускает всех). Геометрия зафиксирована на 100/30/30, гейт остался ручным в `postrun_alpha.sh`, скрипты замера `scripts/audit_walkforward.py` и `scripts/audit_wf_geometry.py` | 2026-07-28 | (этот коммит) |
| (без GSD) | Слой стратегии больше не подбирается по окнам: книга зафиксирована на top-10 (`TUNE_GRID = {"top_k": (10,)}`, `TZParams.top_k = 10`) под контур top-k / drop-n (`ALPHA_TK_TOPK=10`, `ALPHA_TK_NDROP=1`). Порядок кандидатов сохраняется (Spearman по calmar +0.967), уровень метрик ниже (средний calmar +0.779 -> +0.693), кандидат считается 0.5 с вместо 3.6 с; архивы до и после несопоставимы по уровню | 2026-07-28 | (этот коммит) |
| (без GSD) | П-4 и П-5 отчёта об аудите: walk-forward убран из приспособленности, метрики кандидата считаются одним проходом `simulate_topk_dropout(k=10, n_drop=1, fee=3e-4)` с SIM_START, то есть на поставляемой книге; ветка выбора по val-блоку и `_val_score` закомментированы, `_tk_card_from_wf` заменена на `_tk_card_from_book`. Замер: нарезка на окна при фиксированной книге давала побитово ту же кривую (0.000e+00 на 2521 баре); расчёт кандидата ускорился примерно в восемь раз | 2026-07-28 | (этот коммит) |
| (без GSD) | Обвязка репозитория: `Makefile` (env/lint/test/smoke/run/stop/panel/audit-fitness), `CONTRIBUTING.md` (порядок работы, стиль, запреты), `CHANGELOG.md`, шаблоны `.github/` для задач и запросов на слияние, проверка синтаксиса в GitHub Actions (полный сьют остаётся локальным: нужна панель и тяжёлые зависимости) | 2026-07-28 | (этот коммит) |

## Deferred Items

Items acknowledged and carried forward from previous milestone close:

| Category | Item | Status | Deferred At |
|----------|------|--------|-------------|
| Механизм | NOV-01 анти-клоновый дисконт/гейт по корреляции (v2) | Deferred | 2026-07-17 |
| Инфраструктура | PRE-01 дешёвый предскрин кандидатов до walk-forward (v2) | Deferred | 2026-07-17 |
| Инфраструктура | ISL-01 мульти-остров с разными LLM и миграцией (v2) | Deferred | 2026-07-17 |

## Session Continuity

Last session: 2026-07-28
Stopped at: quick 260728-j5d complete: build_run_contract.py + postrun_alpha.sh + run_alpha.sh, 547 passed / 2 skipped; ни один прогон не запускался
Resume file: None
