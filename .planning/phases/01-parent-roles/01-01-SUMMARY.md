---
phase: 01-parent-roles
plan: 01
status: complete
tasks_completed: 2/2
requirements: [SEL-01, SEL-02, SEL-05]
key-files:
  created:
    - src/gigaevo_core/gigaevo/evolution/mutation/role_operator.py
    - tests/test_role_parent_selector.py
    - tests/test_role_aware_operator.py
  modified:
    - src/gigaevo_core/gigaevo/evolution/mutation/parent_selector.py (append-only, new class)
commits:
  - 6d255df: "test(01-01): add failing tests for RoleBasedParentSelector"
  - 9eaa38e: "feat(01-01): RoleBasedParentSelector — exploit + explore + inspirations-as-metadata"
  - e5a9608: "test(01-01): add failing tests for RoleAwareLLMMutationOperator"
  - 965d0dc: "feat(01-01): RoleAwareLLMMutationOperator — stamp parent_roles into child metadata"
duration: ~15m (2026-07-17T03:22Z start)
---

# Phase 1 Plan 01: RoleBasedParentSelector + RoleAwareLLMMutationOperator Summary

Структурированный отбор родителей (exploit по sigmoid-фитнесу + explore по min child_count + 1-2 inspirations как метаданные-контекст) и штамп parent_roles в метаданные ребёнка — два новых класса, чисто аддитивно, дефолтный контур не тронут.

## What Shipped

**Task 1 — `RoleBasedParentSelector`** (дописан в конец `parent_selector.py`, существующие классы байт-в-байт):
- exploit: стохастический выбор весом `s_i = expit(lambda_·(F_i − median(F)))` — переиспользованы `scipy.special.expit` и `weighted_sample_without_replacement` (формула WeightedEliteSelector, elite_selectors.py:221-223).
- explore: минимальный `lineage.child_count` среди оставшихся (исключая exploit), ties случайно; exploit != explore гарантированно.
- inspirations (дефолт 2 = 1 top-fitness + случайные): сериализованы блоком «INSPIRATIONS (context only — do NOT treat as parents):» в `mutation_context` КОПИИ exploit + список полных id в `metadata['inspiration_ids']`; НИКОГДА не попадают в yielded-список (защита lineage/child_count, engine/mutation.py:107-112).
- Роли на копиях: `model_copy(update={"metadata": {**p.metadata, ...}})` со свежим dict; оригиналы слейта не мутируются. Роль-заголовки «ROLE: exploit …» / «ROLE: explore …» дописаны поверх существующего mutation_context (не перезаписывая его).
- Деградации: пустой слейт → ничего; 1 элемент → один yield; слейт из 2 → inspirations пусты. Итератор бесконечный, exploit/inspirations пере-сэмплируются на каждом yield.
- Канонические ключи — класс-константы: `ROLE_METADATA_KEY="parent_role"`, `INSPIRATION_IDS_METADATA_KEY="inspiration_ids"`.

**Task 2 — `RoleAwareLLMMutationOperator`** (новый файл `role_operator.py`):
- `_build_parent_roles(parents)` — чистый staticmethod: `{"exploit": id, "explore": id, "inspirations": [ids]}` из тегов `parent_role` + стэша `inspiration_ids`; позиционный фолбэк для нетегированных родителей; значения только JSON-native.
- `mutate_single`: `super().mutate_single(...)` → None passthrough → `spec.metadata['parent_roles'] = ...` → loguru-info роль-строка с short_id exploit/explore.
- Конструктор: `*, num_inspirations: int = 2, **kwargs` — принимает все kwargs LLMMutationOperator (сигнатура _base.yaml), `mutation_operator.py` не тронут.

## Acceptance Evidence

- `PYTHONPATH=src <main-repo>/.venv/bin/python -m pytest tests/test_role_parent_selector.py tests/test_role_aware_operator.py -q` → **26 passed**.
- `pytest tests/ -q -k "role"` → 26 passed, 233 deselected.
- Полный прогон `pytest tests/ -q` → **251 passed, 8 skipped** (скипы environment-gated: redis :6391 / data/panel отсутствуют в worktree), 0 регрессий.
- Именованные тесты-гейты плана присутствуют и зелёные: `test_inspirations_never_in_yielded_parents` (T-1-02/VER-01), `test_slate_originals_not_mutated` (T-1-01), `test_copy_metadata_json_native` + `test_child_carries_parent_roles_json_native` (T-1-03), `test_role_header_in_both_copies` (входной контракт 01-04).
- `grep -c "class RoleBasedParentSelector" parent_selector.py` = 1; RandomParentSelector/AllCombinationsParentSelector на месте; `grep -c "class RoleAwareLLMMutationOperator" role_operator.py` = 1.
- Freeze-гейт: `git diff` по mutation_operator.py, llm/agents/mutation.py, engine/*, config/algorithm/factor_3d.yaml, config/evolution/*, config/constants/evolution.yaml, prompts/, base.py, constants.py, program.py, strategies/* — **пусто**.
- Мой diff против merge-base (db6def9): ровно 4 разрешённых файла, 814 insertions, **0 deletions**.

## Deviations from Plan

**1. [Rule 2 — correctness, по указанию координатора] `num_parents` в конструкторе RoleBasedParentSelector**
- **Found during:** Task 1 (интеграционная находка композиционного гейта плана 01-02).
- **Issue:** OmegaConf-мердж узла `parent_selector` наследует sibling-ключ `num_parents: ${num_parents}` из `config/evolution/default.yaml`; рекурсивное инстанцирование run.py передало бы `num_parents=2` в конструктор → TypeError на смоук-запуске 01-04.
- **Fix:** добавлен принимаемый-но-неиспользуемый параметр `num_parents: int = 2`; при значении != 2 — loguru-warning «ignored»; селектор всегда отдаёт ровно 2 реальных родителей. Юнит-тест `test_num_parents_accepted_but_ignored`.
- **Files:** parent_selector.py, tests/test_role_parent_selector.py. **Commit:** 9eaa38e.

**2. [Design completion — канал inspiration-ids] `metadata['inspiration_ids']` на копии exploit**
- **Issue:** Task 2 требует `parent_roles["inspirations"] = [<ids>]`, но единственный канал селектор→оператор — метаданные yielded-копий; Task 1 явно описывал только текстовый блок в mutation_context (парсить текст — хрупко).
- **Fix:** селектор дополнительно кладёт полные id inspirations JSON-native списком в `exploit_copy.metadata['inspiration_ids']` (класс-константа); оператор читает оттуда. Соответствует key_links плана (метаданные копий как канал ролей).

**3. [Minor] Фолбэк explore в `_build_parent_roles`**
- План: «дефолт exploit=parents[0].id, explore=parents[1].id». Реализовано: explore-фолбэк = первый родитель с id != exploit_id (для полностью нетегированной пары это ровно parents[1]; для смешанного случая исключает назначение одного id на обе роли). Покрыто тестами fallback/single-parent.

**Инфраструктурная адаптация (не девиация):** verify-команды плана используют `.venv/bin/python`; в worktree .venv нет — использован абсолютный интерпретатор основного чекаута (по инструкции окружения). Имя тест-файла оператора — по плану `tests/test_role_aware_operator.py` (в промпте оркестратора упоминался `test_role_operator.py` — план авторитетен; финальный `-k "role"` покрывает оба варианта).

## TDD Gate Compliance

RED→GREEN для обеих задач: `test(01-01)` 6d255df → `feat(01-01)` 9eaa38e (Task 1); `test(01-01)` e5a9608 → `feat(01-01)` 965d0dc (Task 2). RED-фазы падали на отсутствующем классе/модуле; REFACTOR-коммиты не потребовались.

## Known Stubs

None — оба класса полностью подключаемы; заглушек/плейсхолдеров нет.

## Notes for Orchestrator

- Ветка worktree: `worktree-agent-ac151ed07a73254f1`, 4 коммита поверх merge-base db6def9; конфликтов с main (df4be18, включая уже смерженный 01-02 factor_3d_roles.yaml) не ожидается — пересечения файлов нет.
- 01-02 конфиг ссылается на оба класса — после мержа этой ветки `algorithm=factor_3d_roles --cfg job` гейт должен резолвить оба `_target_` (класс принимает `num_parents` из композиции — деви��ция №1).
- Для 01-04: строки-маркеры в дампах промптов — «ROLE: exploit», «ROLE: explore», «INSPIRATIONS (context only — do NOT treat as parents):»; ключи метаданных ребёнка — `parent_roles` (exploit/explore/inspirations), на родительских копиях — `parent_role`, `inspiration_ids`.
- STATE.md/ROADMAP.md не тронуты (по ограничению оркестратора).

## Self-Check: PASSED

- FOUND: src/gigaevo_core/gigaevo/evolution/mutation/role_operator.py
- FOUND: tests/test_role_parent_selector.py, tests/test_role_aware_operator.py
- FOUND: class RoleBasedParentSelector (1 match), class RoleAwareLLMMutationOperator (1 match)
- FOUND: commits 6d255df, 9eaa38e, e5a9608, 965d0dc
- PASSED: pytest -k "role" (26), полный suite 251 passed / 0 failed, 0 deletions, frozen paths clean
