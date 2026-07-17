# Phase 1: Роли родителей и расширение элит - Context

**Gathered:** 2026-07-17
**Status:** Ready for planning
**Source:** Прямое ТЗ пользователя (команда /gsd:plan-phase 2026-07-17, повторено дословно), экспресс-путь без discuss-phase

<domain>
## Phase Boundary

Заменить случайную пару родителей структурированными ролями в отборе родителей для LLM-мутаций и расширить пул элит эпохи, в отдельном конфиге, не трогая дефолтный контур. Дословное ТЗ: «Роли родителей вместо случайной пары. Сейчас на мутацию идёт случайная пара из пяти элит эпохи (AllCombinationsParentSelector, num_parents=2). Рабочая схема из ShinkaEvolve и DeepMind AlphaEvolve: один exploit-родитель (высокий фитнес), один explore-родитель (из редко посещаемой клетки сетки или с малым child_count) плюс 1-2 "inspirations" в промпт без статуса родителя. Дёшево: это правка parent_selector и шаблона промпта, движок уже умеет читать архив по клеткам. И поднять max_elites_per_generation до 10».

</domain>

<decisions>
## Implementation Decisions

### Locked (пользователь + роадмап)
- Схема ролей: exploit-родитель (высокий фитнес) + explore-родитель (редко посещаемая клетка сетки ИЛИ низкий child_count) + 1-2 inspirations в промпте без статуса родителя (SEL-01, SEL-02)
- max_elites_per_generation: 5 → 10 в новом конфиге; пространство пар за эпоху 10 → 45 (SEL-03)
- Подключение отдельным конфигом algorithm=factor_3d_roles; дефолтный factor_3d и резюмы exp11/12 байт-в-байт не тронуты (SEL-04)
- Роли фиксируются в метаданных и логах мутанта (SEL-05)
- Смоук-метрики разнообразия: доля мутаций на доминирующую семью, покрытие клеток архива, доля повторных родительских пар; сравнение с бейзлайн-смоуком factor_3d тем же бюджетом (VER-01, VER-02)
- Гейт фазы: корректность (тесты + видимость ролей в логах) + смоук-сравнение; полный A/B с exp11/12 не является гейтом (решение из PROJECT.md)

### Claude's Discretion
- Имя и API нового селектора (например RoleBasedParentSelector в parent_selector.py рядом с существующими ABC), сигнатура передачи ролей в промпт
- Определение «редко посещаемой клетки» (число посещений/возраст) и баланс между explore-по-клетке и explore-по-child_count
- Формат блока inspirations в шаблоне промпта (сколько метрик показывать, как помечать «не родитель»)
- Где считать смоук-метрики (скрипт поверх Redis-архива или лога прогона)

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Код контура (разобран в сессии 2026-07-17)
- `src/gigaevo_core/gigaevo/evolution/mutation/parent_selector.py` — ABC ParentSelector, AllCombinationsParentSelector (текущий, num_parents=2)
- `src/gigaevo_core/gigaevo/evolution/strategies/elite_selectors.py` — WeightedEliteSelector (sigmoid(λ·(F−median))·1/(1+child_count))
- `src/gigaevo_core/gigaevo/evolution/engine/steady_state.py` — кэш элит на эпоху (_get_cached_elites), _create_single_mutant, generate_mutations(limit=1)
- `src/gigaevo_core/gigaevo/evolution/engine/core.py:374` — strategy.select_elites(total=max_elites_per_generation)
- `src/gigaevo_core/gigaevo/evolution/strategies/island.py`, `multi_island.py` — MAP-Elites архив, доступ к клеткам
- `src/gigaevo_core/config/algorithm/factor_3d.yaml` — текущий конфиг (оси, селекторы); factor_3d_roles делается по его образцу
- `src/gigaevo_core/config/evolution/default.yaml` — wiring parent_selector; `config/constants/evolution.yaml` — max_elites_per_generation=5, num_parents=2
- `src/gigaevo_core/gigaevo/evolution/mutation/mutation_operator.py` + `llm/agents/` + `prompts/` — как строится промпт мутации (куда вставлять inspirations)

### ВАЖНО: замок ядра
- CLAUDE.md объявляет `src/gigaevo_core/gigaevo/` frozen (core-v1). Эта фаза ПО НЕОБХОДИМОСТИ добавляет код селектора в gigaevo (новый класс рядом с существующими, аддитивно, без правки существующих классов) — это осознанное, минимальное исключение, зафиксировать в плане отдельной строкой: только НОВЫЕ классы/файлы + конфиг, существующее поведение неизменно, дефолтные конфиги нетронуты.

### Фон
- `.planning/codebase/ARCHITECTURE.md`, `CONVENTIONS.md`, `TESTING.md`
- `docs/factor_evolution_fitness_benchmarks.md` — паттерн parent+inspirations (ShinkaEvolve, DeepMind AlphaEvolve)

</canonical_refs>

<specifics>
## Specific Ideas

- Мотивация из данных: exp_9 ~90% мутаций на семью residual-momentum; при 5 элитах и 20 мутациях эпохи всего 10 уникальных пар
- ShinkaEvolve: взвешивание родителей sigmoid-фитнес × новизна (уже частично реализовано в WeightedEliteSelector); их схема отбора: родитель + несколько inspirations в контексте промпта
- DeepMind AlphaEvolve: prompt sampling с одним основным родителем и несколькими вдохновляющими программами из архива

</specifics>

<deferred>
## Deferred Ideas

- Архетипы мутаций и диагностика родителя в промпте: Фаза 2
- Память уроков в task_description: Фаза 3
- Новизна в фитнесе/допуске, предскрин: v2 (REQUIREMENTS)

</deferred>

---

*Phase: 01-parent-roles*
*Context gathered: 2026-07-17 via user instruction express path*
