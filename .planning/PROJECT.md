# evolve_alpha: качество и разнообразие мутаций

## What This Is

Действующий пайплайн эволюционного поиска альфа-факторов на акциях MOEX: LLM переписывает python-код факторов, MAP-Elites хранит лучших по нишам поведения, walk-forward симуляция считает фитнес, статистический отбор (stage 2) и комбайнер (stage 3) собирают библиотеку и портфель. Этот GSD-проект улучшает один контур: как выбираются родители и как устроены мутации, чтобы за тот же бюджет LLM и CPU получать больше независимых работающих механизмов.

## Core Value

Больше разнообразных и качественных мутаций за тот же бюджет: доля мутаций, крутящихся вокруг одной доминирующей семьи, падает, покрытие ниш архива растёт, и это не ломает сравнимость с действующими экспериментами (exp11/12) и методологию отбора.

## Requirements

### Validated

- ✓ MAP-Elites архив 3D (ic_decay_horizon, factor_autocorr, style_max_corr) с WeightedEliteSelector (сигмоида по фитнесу × 1/(1+child_count), с exp_11) — existing
- ✓ Steady-state движок: эпохи, кэш элит, параллельные DAG-оценки, резюм по Redis RDB — existing
- ✓ Фитнес walk-forward (tz_sim), stage-2 гейты (7 статтестов на нетронутых окнах), stage-3 комбайнер rolling ICIR — existing
- ✓ Промпт мутации с task_description с диска (EVIDENCE-блок), 2 случайных родителя из 5 элит эпохи — existing
- ✓ A/B-инфраструктура запусков и артефакты champion/library с lineage (exp_7..exp_12) — existing

### Active

- [ ] Роли родителей: exploit-родитель (высокий фитнес) + explore-родитель (редкая клетка или малый child_count) + 1-2 inspirations в промпте без статуса родителя (фаза 1)
- [ ] max_elites_per_generation: 5 → 10 в новом конфиге (фаза 1)
- [ ] Портфель архетипов мутаций (директивы: кроссовер механизмов, упрощение, смена поля данных, инверсия гипотезы...) + диагностика родителя «где ломается» в промпте (фаза 2)
- [ ] Память уроков: автоматический раздел в task_description из категоризованных провалов и удачных правок (фаза 3)

### Out of Scope

- Новизна (анти-клоновый дисконт или гейт по корреляции с архивом) в фитнесе или допуске — меняет семантику фитнеса, требует отдельного пре-регистрированного A/B; кандидат на v2
- Дешёвый предскрин кандидатов до полного walk-forward — инфраструктурная оптимизация, не зависит от селекции; v2
- Острова с разными LLM и миграцией — v2
- Любые изменения самого фитнеса, stage-2 гейтов и stage-3 комбайнера — за пределами проекта, чтобы не смешиваться с действующими экспериментальными контурами
- Правка дефолтного algorithm=factor_3d — совместимость с резюмами exp11/12 важнее удобства

## Context

- Рабочий код: `src/gigaevo_core/gigaevo/evolution/mutation/parent_selector.py` (AllCombinationsParentSelector, num_parents=2), `evolution/strategies/elite_selectors.py` (WeightedEliteSelector), `evolution/engine/{core,steady_state}.py` (кэш элит на эпоху, max_elites_per_generation=5 в `config/constants/evolution.yaml`), конфиг `src/gigaevo_core/config/algorithm/factor_3d.yaml`.
- Мотивация из собственных данных: в exp_9 около 90% мутаций приходились на семью residual-momentum; WeightedEliteSelector (exp_11) ослабил монополию, но пары всё ещё случайные, и с 5 элитами на эпоху при 20 мутациях пространство пар исчерпывается (10 уникальных пар).
- Дизайн-источник: обзор литературы `docs/factor_evolution_fitness_benchmarks.md` (2026-07-17): схема exploit/explore/inspirations из ShinkaEvolve и DeepMind AlphaEvolve; диагностика слабостей родителя в промпте из Alpha Jungle (AAAI-26); память уроков из AlphaMemo и FAMA chain-of-experience.
- Известные грабли движка: displacement в MAP-архиве (вытеснение по фитнесу без учёта гейт-ценности), orphan-discard циклы после рестартов пода, Redis RDB на NFS.
- Карта кодовой базы: `.planning/codebase/` (7 документов, generated 2026-07-17).

## Constraints

- **Совместимость**: новый селектор и промпт-вариант подключаются отдельным конфигом `algorithm=factor_3d_roles`; дефолт `factor_3d` и резюмы exp11/12 не изменяются
- **Tech stack**: Python 3.11+, Hydra-инстанцирование через `_target_`, pydantic-модели, Redis-хранилище, pytest — новые классы следуют существующим ABC (ParentSelector, EliteSelector)
- **Бюджет**: смоук-прогоны короткие (единицы эпох, дешёвая LLM); полный A/B с exp11/12 не является гейтом фаз
- **Верификация разнообразия**: метрики смоука — доля мутаций на доминирующую семью, покрытие клеток архива, доля повторных пар родителей; сравнение с бейзлайн-смоуком на factor_3d

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Отдельный конфиг factor_3d_roles вместо правки factor_3d | Резюмы и сравнимость exp11/12 дороже удобства дефолта | — Pending |
| Роли родителей по схеме ShinkaEvolve / DeepMind AlphaEvolve | Монополия семьи в exp_9; паттерн подтверждён литобзором | — Pending |
| Гейт фазы 1 = корректность + смоук-метрики разнообразия, без полного A/B | Полный A/B дорог и зависит от бюджета OpenRouter; закрытие фазы не должно ждать недели | — Pending |
| v1-бэклог: архетипы мутаций + память уроков; новизна и предскрин в v2 | Пользовательский выбор скоупа 2026-07-17 | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd:complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-07-17 after initialization*
