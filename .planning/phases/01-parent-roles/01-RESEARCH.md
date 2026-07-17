# Phase 1: Роли родителей и расширение элит - Research

**Researched:** 2026-07-17
**Domain:** Evolutionary engine internals — LLM-mutation parent selection, MAP-Elites archive, Hydra config composition (in-repo `gigaevo` core)
**Confidence:** HIGH (full source path traced; one Hydra-composition item verified by dry-run)

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- Схема ролей: exploit-родитель (высокий фитнес) + explore-родитель (редко посещаемая клетка сетки ИЛИ низкий child_count) + 1-2 inspirations в промпте без статуса родителя (SEL-01, SEL-02)
- max_elites_per_generation: 5 → 10 в новом конфиге; пространство пар за эпоху 10 → 45 (SEL-03)
- Подключение отдельным конфигом `algorithm=factor_3d_roles`; дефолтный `factor_3d` и резюмы exp11/12 байт-в-байт не тронуты (SEL-04)
- Роли фиксируются в метаданных и логах мутанта (SEL-05)
- Смоук-метрики разнообразия: доля мутаций на доминирующую семью, покрытие клеток архива, доля повторных родительских пар; сравнение с бейзлайн-смоуком factor_3d тем же бюджетом (VER-01, VER-02)
- Гейт фазы: корректность (тесты + видимость ролей в логах) + смоук-сравнение; полный A/B с exp11/12 не является гейтом

### Claude's Discretion
- Имя и API нового селектора (напр. `RoleBasedParentSelector` рядом с ABC), сигнатура передачи ролей в промпт
- Определение «редко посещаемой клетки» (число посещений/возраст) и баланс между explore-по-клетке и explore-по-child_count
- Формат блока inspirations в шаблоне промпта (сколько метрик, как помечать «не родитель»)
- Где считать смоук-метрики (скрипт поверх Redis-архива или лога прогона)

### Deferred Ideas (OUT OF SCOPE)
- Архетипы мутаций и диагностика родителя в промпте: Фаза 2
- Память уроков в task_description: Фаза 3
- Новизна в фитнесе/допуске, предскрин: v2 (REQUIREMENTS)
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| SEL-01 | Exploit + explore parent instead of two random elites | Explore-signal ground truth (child_count) + Integration map: new `RoleBasedParentSelector` on the cached slate; exploit = fitness-weighted, explore = `1/(1+child_count)`-weighted |
| SEL-02 | 1-2 inspirations as context, not parents | Inspirations must NOT enter the yielded parent list (engine adds every yielded parent to the child's lineage — `engine/mutation.py:107-112`); ride them as metadata on a parent copy → rendered by existing agent |
| SEL-03 | `max_elites_per_generation` 5 → 10 (pair space 10 → 45) | Hydra wiring: override the global key in `factor_3d_roles.yaml`; dry-run confirmed propagation via interpolation |
| SEL-04 | New mode via `algorithm=factor_3d_roles`; default `factor_3d` byte-unchanged | Additive-only footprint: zero edits to existing configs/classes; all new artifacts are new classes/files |
| SEL-05 | Roles recorded in mutant metadata + logs | `Program.from_mutation_spec` copies `spec.metadata` into the child (`program.py:249-251`) → a thin role-aware operator stamps `parent_roles`; operator also logs |
| VER-01 | Smoke metrics: dominant-family share, cell coverage, repeat-pair share | Smoke metrics design: reuse `build_experiment.load_programs` Redis read; roles in metadata make family attribution exact |
| VER-02 | Compare roles-smoke vs `factor_3d` baseline-smoke, same budget | Baseline-vs-roles recipe: identical `max_generations` + `max_mutations_per_generation` + `llm` + seeds; only elite pool + selector differ |
</phase_requirements>

## Summary

This phase replaces the random-pair `AllCombinationsParentSelector` with a role-structured selector (exploit + explore + inspirations) on a 10-elite slate, wired through a new `algorithm=factor_3d_roles` Hydra config, and adds a smoke-diversity script. The entire feature is **additive**: the codebase already routes parent selection through a pluggable `ParentSelector` ABC and a fully config-driven object graph, so nothing existing needs editing. The core integration fact — traced end-to-end through the engine — is that the parent selector only ever sees the **cached epoch slate of elites** (`SteadyState._get_cached_elites` → `generate_mutations(elites, parent_selector, limit=1)`), never the full archive. For a single-island `factor_3d` run those 10 slate elites each occupy a **distinct** MAP-Elites cell, so "explore = lowest `child_count` in the slate" is a valid, zero-cost approximation of "rarely-visited cell" without any archive access or engine change.

Two constraints shape the design. First, inspirations must **not** be in the yielded parent list, because `generate_mutations` (engine/mutation.py:107-112) adds the child to *every* yielded parent's lineage — putting inspirations there would make them genealogical parents and inflate exactly the `child_count`/family metrics we are trying to measure. Inspirations therefore ride as metadata on a parent copy and are rendered into the prompt by the existing agent's `_build_parent_blocks` (which already dumps `metadata['mutation_context']` verbatim after each parent's code). Second, the slate elites are shared, cached objects reused by concurrent steady-state mutation tasks, so the selector must tag roles on **copies** (`model_copy` with a fresh metadata dict), never mutate the shared originals.

**Primary recommendation:** Ship **two new classes + one config + one script** — `RoleBasedParentSelector` (appended to `parent_selector.py`), `RoleAwareLLMMutationOperator` (new file `role_operator.py`, thin subclass that stamps `parent_roles` into child metadata for SEL-05), `config/algorithm/factor_3d_roles.yaml` (overrides `parent_selector`, `max_elites_per_generation: 10`, `mutation_operator`), and `scripts/smoke_diversity_report.py`. No new agent and no prompt-template file are strictly required; roles+inspirations reach the prompt via the parent-copy `mutation_context` metadata the existing agent already renders. Gate the config with a `--cfg job` dry-run to confirm the resolved `parent_selector._target_`, `max_elites_per_generation`, and `mutation_operator._target_` before any real run.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Choose exploit/explore roles + inspirations | Parent selection (`ParentSelector`) | — | This is exactly the ABC's job; roles are a selection policy |
| Compute explore signal (`child_count`) | Parent selection | Program model (`lineage.child_count`) | Signal already lives on `Program.lineage`; selector reads it from the slate |
| Render roles + inspirations into the prompt | Mutation agent (existing `_build_parent_blocks`) | Parent selector (writes `mutation_context` on copies) | Agent already renders per-parent context verbatim; no new renderer needed |
| Record roles in child metadata (SEL-05) | Mutation operator (`RoleAwareLLMMutationOperator`) | Program model (`from_mutation_spec` copies `spec.metadata`) | Operator is the only place `spec.metadata` is built → the one seam that lands in the child |
| Expand elite pool 5 → 10 (SEL-03) | Hydra config / engine config | Strategy `select_elites(total=…)` | `max_elites_per_generation` is a config global read by the engine |
| Smoke diversity metrics (VER-01/02) | Offline script over Redis | `build_experiment.load_programs` | Runs after the loop; reads program JSON from Redis, never touches the engine |

## Standard Stack

No new libraries. This phase is pure in-repo integration on the existing stack.

### Core (already installed — versions from `requirements.lock.txt` / CLAUDE.md)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python | 3.12.13 (`uv`) | All new code | Project pin `>=3.12,<3.13` |
| hydra-core | >=1.3 | New `factor_3d_roles.yaml`, `_target_` instantiation | Every run's object graph is Hydra-composed |
| omegaconf | >=2.3 | `${…}` interpolation that propagates the global overrides | Confirmed by dry-run |
| pydantic | v2 (>=2.0) | `Program`/`MutationSpec` are pydantic models; `model_copy` for role-tagged copies | Codebase-wide config/schema convention |
| redis / fakeredis | >=5.0 / >=2.0 | Smoke script reads program JSON; unit tests can use fakeredis | Redis is the only cross-task shared state |
| pytest | 9.1.1 | Unit tests for selector/operator | `PYTHONPATH=src .venv/bin/python -m pytest tests/` |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Roles-in-metadata + thin operator | New `RoleAwareMutationAgent` subclass + custom `mutation/user.txt` template dir | Cleaner prompt structure (dedicated inspirations section) but 2 extra artifacts; CONTEXT marks inspiration format as Claude's discretion. Present as fallback, not primary. |
| `algorithm=factor_3d_roles` sets globals | New `experiment/factor_3d_roles.yaml` (globals in experiment body) | Experiment-body overrides have guaranteed last-writer precedence, but user explicitly asked for `algorithm=factor_3d_roles`. Keep as fallback if dry-run shows precedence issue. |

**Installation:** none — `git`-free environment, editable `gigaevo` already installed.

## Package Legitimacy Audit

**Not applicable — this phase installs zero external packages.** All work is additive Python within the existing `gigaevo` editable package plus one Hydra YAML and one script. No `npm`/`pip`/`cargo` install occurs, so no slopcheck/registry audit is required.

## Integration Map (selector → operator → prompt → metadata)

Traced end-to-end. All paths are `src/gigaevo_core/gigaevo/…` unless noted.

### The one contract the engine depends on
`ParentSelector.create_parent_iterator(available_parents: list[Program]) -> Iterator[list[Program]]`
(`evolution/mutation/parent_selector.py:14-25`). Existing impls: `RandomParentSelector` (infinite stream), `AllCombinationsParentSelector` (`:52-83`, `num_parents=2`).

### Data flow (steady-state, the alpha_factors default)
1. **Epoch boundary** caches the slate: `SteadyState._epoch_refresh` → `_select_elites_for_mutation()` → `strategy.select_elites(total=max_elites_per_generation)` (`engine/core.py:374-377`). Cached in `self._cached_elites` (`engine/steady_state.py:560`, read by `_get_cached_elites` `:254-266`).
2. **Per mutation** (`_produce_one_mutant` `:218-252`): `elites = _get_cached_elites()` → `_create_single_mutant(elites)` (`:268-281`) → `generate_mutations(elites, mutator=…, parent_selector=self.config.parent_selector, limit=1, iteration=…)`.
3. **`generate_mutations`** (`engine/mutation.py:17-159`):
   - `parent_iterator = parent_selector.create_parent_iterator(elites)` (`:40`) — **selector sees only the slate `elites`, never the archive.**
   - takes `limit=1` selection → `parents: list[Program]` (`:42-46`).
   - `mutation_spec = await mutator.mutate_single(parents)` (`:69`).
   - `program = Program.from_mutation_spec(mutation_spec)` (`:79`) → sets `child.lineage.parents = [p.id for p in spec.parents]` and copies `spec.metadata` into the child.
   - `program.set_metadata("iteration", iteration)` (`:80`).
   - **Lineage side-effect** (`:107-112`): `for parent in parents: fresh_parent = storage.get(parent.id); fresh_parent.lineage.add_child(program.id)` — **iterates the ORIGINAL yielded list**, so every yielded parent's `child_count` increments. (This is why inspirations must not be yielded.)
4. **Operator** (`LLMMutationOperator.mutate_single` `mutation_operator.py:102-179`): `result = await self.agent.arun(input=parents_for_mutation)` (`:133-135`); builds `mutation_metadata` (model, prompt_id, structured_output — `:153-169`); `MutationSpec(code, parents=selected_parents, metadata=mutation_metadata)` (`:171-176`). **`mutation_metadata` is the only seam that reaches the child's metadata.**
5. **Agent prompt build** (`llm/agents/mutation.py`): `build_user_prompt(parents)` (`:351-360`) → `_build_parent_blocks(parents)` (`:362-377`):
   ```
   === Parent {i+1} ===
   ```python
   {p.code}
   ```
   {p.metadata.get("mutation_context") or ""}
   ```
   The user template is just `{count}` + `{parent_blocks}` (`prompts/mutation/user.txt:146`). **Whatever is in each parent's `mutation_context` metadata is rendered verbatim.**

### The role channel (the crux — recommended design)
The only channel from selector → operator/agent is the `Program` objects in the yielded list. Therefore:
- **Roles ride on parent-copy metadata.** `RoleBasedParentSelector` yields `[exploit_copy, explore_copy]` where each copy carries `metadata['parent_role'] = "exploit"|"explore"` and a role header + inspirations block **prepended into a copy of `metadata['mutation_context']`**. The existing agent renders them; **no new agent, no template edit**.
- **Inspirations never enter the yielded list** (avoids the `:107-112` lineage inflation). They are 1-2 other slate elites, serialized (id + code + short metrics) into `exploit_copy.metadata['mutation_context']` as a clearly-labelled "INSPIRATIONS (context only — do NOT treat as parents)" section.
- **SEL-05 via the operator.** `RoleAwareLLMMutationOperator.mutate_single` reads `parent_role` from the received parents, calls `super().mutate_single(parents)`, then stamps `spec.metadata['parent_roles'] = {"exploit": <id>, "explore": <id>, "inspirations": [<ids>]}` (+ optional `parent_child_counts`). `Program.from_mutation_spec` (`program.py:249-251`) copies `spec.metadata` into the child, so the roles land in the mutant's persisted metadata and are readable from Redis. The operator also emits a role log line.

### Why not reach the archive directly (risk question #9)
`generate_mutations` hands the selector only the slate; giving the selector the strategy/archive would require changing `generate_mutations`' signature or `_create_single_mutant` — both frozen `gigaevo`. Keep explore **inside the slate**. For single-island `factor_3d` (`config/constants/islands.yaml:8` `island_id: fitness_island`), `select_elites(10)` pulls up to 10 elites from **distinct cells** (`strategies/island.py:169-205`, `strategies/multi_island.py:122-203`), so slate-local `min child_count` ≈ rarely-mutated cell. Deeper archive reach is a v2 engine change, out of scope.

## Explore-Signal Ground Truth (what actually exists for cells / child_count)

| Signal | Exists? | Where | Verdict |
|--------|---------|-------|---------|
| `child_count` per program | **Yes** | `Lineage.child_count = len(self.children)` (`programs/program.py:94-96`) | **Use this.** Cheapest correct explore signal. Already the novelty term in `WeightedEliteSelector` (`elite_selectors.py:217-222`). |
| Per-cell **visit count** | **No** | Archive stores only the current elite per cell (`storage/archive_storage.py` — hash cell→program_id) | Not tracked. Do not invent a counter (would need engine edits). |
| Cell **occupancy age** | **No** | On cell improvement the new elite starts at `child_count=0` | Not tracked directly; `child_count` is a natural proxy ("how often this cell's elite was used as a parent"). |
| Program's cell coordinates | **Derivable, not stored** | Computed on demand: `behavior_space.get_cell(program.metrics)` (`island.py:103`); the `Program` itself carries no cell field | Selector cannot compute cells (has no `behavior_space`). Rely on `child_count` instead. |
| `WeightedEliteSelector` already novelty-biases the slate | Yes | `s=σ(λ(F−median)); h=1/(1+child_count); w=s·h` (`elite_selectors.py:187-230`) | The 10-slate is already novelty-weighted; the role selector then splits it into exploit (fitness) vs explore (novelty). |

**Cheapest correct definition of «редко посещаемая клетка»:** the slate elite with the **lowest `lineage.child_count`** (ties broken randomly). Valid because, in a single-island run, each slate elite is the sole occupant of a distinct cell, so "few children" ≈ "cell rarely used as a mutation source." Within an epoch the slate and its `child_count`s are frozen (they only update on ingestion/refresh at the epoch boundary), so explore identity is stable per epoch — acceptable and matches how `AllCombinations` already operates on the cached slate.

## Prompt Template Plan

- **Template file:** unchanged. `prompts/mutation/user.txt` renders `{parent_blocks}` (built in Python by the agent); `system.txt` renders `{task_description}`+`{metrics_description}`. Neither needs editing.
- **Rendering seam:** `MutationAgent._build_parent_blocks` (`mutation.py:362-377`) already dumps `metadata['mutation_context']` after each parent's code. The `MutationContextStage` (`programs/stages/mutation_context.py:61,72`) populates that key during evaluation, so slate elites carry rich context; the selector **prepends** a role header (and appends the inspirations block to one copy) rather than overwriting.
- **Config-switchability without a new agent:** achieved by the config selecting `RoleBasedParentSelector` + `RoleAwareLLMMutationOperator`; default `factor_3d` keeps `AllCombinationsParentSelector` + `LLMMutationOperator` and renders no role text. The default template is shared and untouched.
- **If a dedicated inspirations section is preferred (Claude's discretion):** `load_prompt` (`prompts/__init__.py:41-58`) falls back to package defaults **per file**, so a custom `prompts.dir` containing only `mutation/user.txt` overrides just that template while all other agents keep defaults. But a custom template only changes the wrapper around `{parent_blocks}` — the per-parent role labels still come from Python. So a template file is optional; the metadata-injection path is sufficient and lighter.
- **Role visibility verification (gate for success criterion 2):** set env `GIGAEVO_PROMPT_LOG_DIR=<dir>` — `MutationAgent._dump_prompt_to_file` (`mutation.py:182-221`) writes the full system+user prompt per mutation with parent UUIDs in the filename. Grep these dumps for the role header + "INSPIRATIONS" block to prove roles reach the LLM.

## Hydra Wiring for `factor_3d_roles` (exact keys)

**Composition facts (verified):**
- `parent_selector` global is set in `config/evolution/default.yaml:8-11` (`AllCombinationsParentSelector`, `num_parents: ${num_parents}`).
- `max_elites_per_generation: 5`, `num_parents: 2` in `config/constants/evolution.yaml:5-7` (pulled via `constants/base.yaml`).
- `mutation_operator` global is set in `config/algorithm/_base.yaml:39-47` (`LLMMutationOperator`).
- `engine_config` interpolates all three: `${parent_selector}`, `${max_elites_per_generation}`, `${mutation_operator}` (`evolution/default.yaml:19-26`, `evolution/steady_state.yaml:10-30`).
- Experiment defaults order (`experiment/alpha_factors.yaml:10-23`): `/constants` → `/evolution: steady_state` → **`/algorithm: factor_3d`** (algorithm composed **after** evolution/constants → algorithm-body globals win).
- **Dry-run evidence:** `run.py … experiment=alpha_factors max_elites_per_generation=10 --cfg job` resolved `max_elites_per_generation: 10` and showed `engine_config.max_elites_per_generation: ${max_elites_per_generation}` / `parent_selector: ${parent_selector}` / `mutation_operator: ${mutation_operator}` — confirming overrides propagate lazily through interpolation.

**New file `config/algorithm/factor_3d_roles.yaml`:**
```yaml
# @package _global_
# Role-structured parent selection on a 10-elite slate. Additive; factor_3d untouched.
defaults:
  - factor_3d      # inherit _base (mutation_operator), behavior_space, islands, evolution_strategy
  - _self_          # our body overrides win

# 5 -> 10 (pair space C(5,2)=10 -> C(10,2)=45)  [SEL-03]
max_elites_per_generation: 10

# Replace the global parent_selector (was AllCombinationsParentSelector)  [SEL-01, SEL-02]
parent_selector:
  _target_: gigaevo.evolution.mutation.parent_selector.RoleBasedParentSelector
  fitness_key: ${primary_key}
  fitness_key_higher_is_better: ${higher_is_better}
  num_inspirations: 2
  lambda_: 10.0            # sigmoid pressure for exploit sampling (matches WeightedEliteSelector)

# Role-aware operator that stamps parent_roles into child metadata  [SEL-05]
mutation_operator:
  _target_: gigaevo.evolution.mutation.role_operator.RoleAwareLLMMutationOperator
  llm_wrapper: ${ref:llm}
  mutation_mode: ${mutation_mode}          # MUST stay "rewrite"
  problem_context: ${problem_context}
  strip_comments_and_docstrings: ${strip_comments_and_docstrings}
  prompts_dir: ${prompts.dir}
  prompt_fetcher: ${prompt_fetcher}
  num_inspirations: 2
```
- `num_parents` (global, still 2) is **unused** by `RoleBasedParentSelector` — harmless. The selector always yields exactly 2 real parents.
- `defaults: [- factor_3d]` is the same sibling-reference pattern `factor_3d.yaml` uses for `- _base` — valid within the `algorithm` group.
- **Mandatory implementation gate:** `run.py … experiment=alpha_factors algorithm=factor_3d_roles --cfg job` and assert resolved `parent_selector._target_` = `RoleBasedParentSelector`, `max_elites_per_generation` = 10, `mutation_operator._target_` = `RoleAwareLLMMutationOperator`. If precedence fails (no in-repo precedent for an algorithm-group cross-group override), fall back to `experiment/factor_3d_roles.yaml` with the same three keys in the experiment body (guaranteed last-writer).

## Additive-Only Footprint

**New artifacts (pure additions):**
| Artifact | Path | Note |
|----------|------|------|
| `RoleBasedParentSelector` | append to `src/gigaevo_core/gigaevo/evolution/mutation/parent_selector.py` | New class beside existing ABC/impls; existing classes untouched (CONTEXT sanctions «новый класс рядом с существующими») |
| `RoleAwareLLMMutationOperator` | new file `src/gigaevo_core/gigaevo/evolution/mutation/role_operator.py` | Thin subclass of `LLMMutationOperator`; no edit to `mutation_operator.py` |
| `factor_3d_roles.yaml` | new `src/gigaevo_core/config/algorithm/factor_3d_roles.yaml` | New Hydra config |
| Smoke script | new `scripts/smoke_diversity_report.py` | Offline; reuses `build_experiment.load_programs` |
| Tests | new `tests/test_role_parent_selector.py` (+ operator) | Repo `tests/`, pytest classes |
| (optional) launch script | new `scripts/launch_factor_3d_roles_smoke.sh` | Belt-and-suspenders CLI overrides |

**Config references use full dotted paths**, so **no re-export edit** is needed — unlike strategy classes surfaced via `strategies/map_elites.py`, the config already points at `gigaevo.evolution.mutation.parent_selector.<Class>` directly (`evolution/default.yaml:9`).

**Unavoidable touches to existing files:** **None.** Zero edits to `default.yaml`, `constants/evolution.yaml`, `factor_3d.yaml`, `_base.yaml`, `mutation_operator.py`, `agents/mutation.py`, `steady_state.py`, `engine/core.py`, `engine/mutation.py`, or any prompt template. Appending a new class to `parent_selector.py` is the only edit to an existing file and adds no behavior to existing classes. This preserves `factor_3d` byte-for-byte and keeps exp11/12 resumes safe (SEL-04).

**Frozen-core note for the plan (single line):** *"This phase adds new classes to `gigaevo` (`RoleBasedParentSelector`, `RoleAwareLLMMutationOperator`) as the CONTEXT-authorized minimal, additive exception to the core freeze — only new classes/files + one new algorithm config; no existing class, default, or config is modified."*

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Fitness×novelty parent weighting | A new sampling math module | `scipy.special.expit` + the `s·h` pattern already in `WeightedEliteSelector` (`elite_selectors.py:187-230`) | Identical to ShinkaEvolve's weighted strategy; reuse the exact formula |
| Weighted sampling without replacement | A custom sampler | `gigaevo.evolution.strategies.utils.weighted_sample_without_replacement` (imported by elite selectors) | Already vetted, used across selectors |
| Reading mutants/roles from Redis for the smoke report | A new Redis client + key scan | `scripts/build_experiment.py::load_programs(redis_db, prefix)` | Exact `<prefix>:program:*` JSON read pattern already exists |
| Passing roles to the child | A new engine field or `generate_mutations` change | `spec.metadata` → copied by `Program.from_mutation_spec` (`program.py:249-251`) | Existing seam already lands operator metadata in the child |
| Copying a Program to tag a role safely | `copy.deepcopy` on the whole graph | `program.model_copy(update={"metadata": {**p.metadata, ...}})` | Pydantic model_copy with a fresh metadata dict isolates the tag from the shared cached slate |

**Key insight:** the engine already provides every seam needed (pluggable `ParentSelector`, `spec.metadata`→child copy, per-parent context rendering, Redis JSON programs). Building any of these from scratch would both duplicate vetted code and risk touching the frozen core.

## Common Pitfalls

### Pitfall 1: Mutating the shared cached slate
**What goes wrong:** tagging `parent_role` directly on slate `Program` objects corrupts other concurrent mutations. **Why:** `_cached_elites` holds shared objects reused by up to `max_in_flight=8` concurrent `_produce_one_mutant` tasks (`steady_state.py:66,225`). **Avoid:** tag on `model_copy` with a **new** metadata dict (shallow copy shares the dict; supply a fresh one). **Warning sign:** roles bleeding across mutants; flaky metadata in logs.

### Pitfall 2: Inspirations leaking into lineage
**What goes wrong:** including inspirations in the yielded parent list makes them genealogical parents and inflates their `child_count`. **Why:** `engine/mutation.py:107-112` iterates the *original* yielded list and calls `lineage.add_child` on each. **Avoid:** yield only `[exploit, explore]`; carry inspirations as metadata. **Warning sign:** dominant-family/repeat-pair metrics not improving; `child_count` on non-parent elites rising.

### Pitfall 3: Non-JSON-native role metadata → pickle path
**What goes wrong:** storing `Program` objects (or non-JSON values) in `parent_roles` forces the pickle+base64 serializer and makes the smoke script's plain-JSON read fail. **Why:** `Program._serialize_metadata` (`program.py:171-178`) uses a fast JSON path only for JSON-native metadata; `build_experiment.load_programs` reads plain JSON. **Avoid:** store only strings/lists (ids, role labels, short metric floats). **Warning sign:** metadata appears as an opaque base64 string in Redis.

### Pitfall 4: Diff mode with 2 parents
**What goes wrong:** `LLMMutationOperator` raises if `mutation_mode=="diff"` and `len(parents)!=1` (`mutation_operator.py:123-126`). **Avoid:** keep `mutation_mode: rewrite` in `factor_3d_roles.yaml` (the default). **Warning sign:** `MutationError: Diff-based mutation requires exactly 1 parent`.

### Pitfall 5: Silent Hydra precedence failure (SEL-04 risk)
**What goes wrong:** if the algorithm-group override doesn't win, the run silently uses `AllCombinationsParentSelector`/5 elites and the smoke "roles" are fake. **Why:** no in-repo precedent for an algorithm-group config overriding a global set by another group. **Avoid:** mandatory `--cfg job` assertion before any real run; optionally add CLI overrides in the launch script. **Warning sign:** dry-run shows `AllCombinationsParentSelector` or `max_elites_per_generation: 5`.

### Pitfall 6: Budget non-parity in the A/B smoke (VER-02)
**What goes wrong:** comparing roles vs baseline with different LLM-call budgets. **Why:** budget = `max_generations × max_mutations_per_generation`; `max_elites=10` does NOT change call count (still `limit=1` per mutation). **Avoid:** identical `max_generations`, `max_mutations_per_generation`, `llm`, seeds; only `algorithm` + `redis.db` differ. **Warning sign:** unequal total mutant counts between the two Redis DBs.

## Smoke Metrics Design (VER-01 / VER-02)

**Reusable pieces:** `scripts/build_experiment.py::load_programs(redis_db, prefix)` (Redis `<prefix>:program:*` JSON read); `scripts/smoke_eval.py` (no-LLM seed sanity, pattern for a small standalone script); `strategies/archive_storage.py::RedisArchiveStorage.size()` returns occupied-cell count. No existing script computes diversity — build a small new `scripts/smoke_diversity_report.py`.

**The three metrics (all computable from persisted program JSON):**
| Metric | Definition | Data source |
|--------|-----------|-------------|
| Dominant-family share | For each mutant, walk `lineage.parents` back via the **exploit** parent (`metadata['parent_roles']['exploit']`) to its root seed; family = root id. Share = max family count / total mutants. | `lineage.parents` chains + `parent_roles` (SEL-05 makes the primary-parent choice exact) |
| Cell coverage | distinct occupied cells / nominal grid (5×4×3 = 60 for `factor_3d`, per `factor_3d.yaml:8`; use current grid if dynamically expanded) | Exact: `RedisArchiveStorage.size()` / archive hash. Fallback: recompute `behavior_space.get_cell(metrics)` from the 3 behavior metrics |
| Repeat-pair share | Unordered pair `(exploit_id, explore_id)` per mutant from `parent_roles` (or the 2 `lineage.parents`); share of pairs seen >1× among all pairs. | `parent_roles` / `lineage.parents` |

**Baseline-vs-roles recipe (same budget, same seeds, cheap LLM):**
```bash
# cheap default LLM = google/gemini-2.5-flash (config/llm/openrouter_gemini_flash.yaml)
# Baseline (factor_3d):
run.py problem.name=alpha_factors problem.dir=$PWD/src/alpha_factors \
  experiment=alpha_factors algorithm=factor_3d \
  max_generations=<K> redis.db=<A>
# Roles (factor_3d_roles):
run.py problem.name=alpha_factors problem.dir=$PWD/src/alpha_factors \
  experiment=alpha_factors algorithm=factor_3d_roles \
  max_generations=<K> redis.db=<B>
# Report + compare:
python scripts/smoke_diversity_report.py --redis-db <A> --label factor_3d
python scripts/smoke_diversity_report.py --redis-db <B> --label factor_3d_roles
```
Both inherit the same `max_mutations_per_generation` and the 60 seeds (`initial_programs/`, unchanged). Success (roadmap criterion 5): dominant-family share and repeat-pair share **lower** under `factor_3d_roles`. Requires a running Redis (`../evolve_strategies/gigaevo_env/bin/redis-server`, per CLAUDE.md) and `OPENAI_API_KEY` (OpenRouter). Unit tests need neither (pure-logic on `Program` lists; `fakeredis` for any storage test).

## ShinkaEvolve / AlphaEvolve Parameter Defaults (cited)

**ShinkaEvolve** — arXiv **2509.19349** (Sakana AI, Sept 2025; the objective's guessed `2506.05305` is **wrong**), repo `github.com/SakanaAI/ShinkaEvolve` `[VERIFIED: web search + repo]`:
- **Parent sampling = "weighted":** `s_i = σ(λ·(F(P_i) − α₀))`, α₀ = **median** fitness; novelty `h_i = 1/(1 + N(P_i))` (N = offspring count); `p_i ∝ s_i·h_i`. `parent_selection_lambda: 10`. `[CITED: arxiv.org/html/2509.19349v1]` — **identical** to gigaevo's `WeightedEliteSelector` (`elite_selectors.py:221-223`), which validates decomposing it into role-specific samplers (exploit≈`s_i`, explore≈`h_i`).
- **Alt strategy = "power law":** `p_i ∝ r_i^{-α}` (rank-based; α=0 uniform, α→∞ hill-climb). `[CITED: arxiv.org/html/2509.19349v1]`
- **Inspirations:** `num_archive_inspirations` (random archive) + `num_top_k_inspirations` (best). Small example config `shinka_small.yaml`: **1 + 1**. Paper default across tasks: **4 archive + 2 top-k**. `[CITED: github.com/SakanaAI/ShinkaEvolve shinka_small.yaml; arxiv 2509.19349]`
- **Islands:** small config `num_islands: 2`, `migration_interval: 10`, `island_elitism: true`, `enforce_island_separation: true`, `archive_size: 40`, `elite_selection_ratio: 0.3`. `[CITED: shinka_small.yaml]` (not adopted — we keep the single `factor_3d` island).

**AlphaEvolve** — Google DeepMind coding-agent white paper (2025) `[VERIFIED: web search]`: prompt sampling draws one **parent** program to improve plus several **inspiration** programs from the database (`parent_program, inspirations = database.sample()`); a MAP-Elites variant samples **5 inspirations, always including the current best**. `[CITED: storage.googleapis.com/deepmind-media/.../AlphaEvolve.pdf]`

**Recommended defaults for us:** `num_inspirations = 2` total (1 top-fitness + 1 random-other-cell), matching ShinkaEvolve's small config and CONTEXT's locked "1-2 inspirations", and appropriate for the ~50-name MOEX universe and short cheap smoke. `[ASSUMED — adapted from cited ranges to our scale; see Assumptions Log A1]`

## Common Anti-Patterns to Avoid
- **Reaching the archive from the selector.** Would require editing `generate_mutations` (frozen). Stay within the slate.
- **A new engine counter for cell visits.** Not needed; `child_count` is the sanctioned proxy.
- **Overwriting `mutation_context`.** Prepend/append on a copy so the rich existing context (metrics/insights/lineage) survives.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python venv (`.venv`) | all code + tests | ✓ | CPython 3.12.13 (`uv`) | — |
| pytest | unit tests | ✓ | 9.1.1 | — |
| Hydra dry-run (`--cfg job`) | wiring verification | ✓ | verified working this session | — |
| Redis server | smoke run only | ⚠ not verified running | — | `../evolve_strategies/gigaevo_env/bin/redis-server` per CLAUDE.md; `fakeredis` for storage unit tests |
| `OPENAI_API_KEY` (OpenRouter) | smoke LLM calls only | ⚠ in `.env` (not verified) | — | Unit tests need no LLM |

**Missing dependencies with no fallback:** none for the correctness gate (tests + `--cfg job` need neither Redis nor LLM). **With fallback:** the diversity smoke (VER-01/02) needs Redis + OpenRouter; unit-testing the selector/operator does not.

## Project Constraints (from CLAUDE.md)
- `src/gigaevo_core/gigaevo/` is **frozen core-v1**; new behavior belongs in problem plugin + Hydra config. This phase takes the CONTEXT-authorized additive exception (new classes only) — record it explicitly in the plan.
- New classes must follow existing ABCs (`ParentSelector`, `EliteSelector`) and the pydantic-config conventions (`Field(default=…, description=…)`, `from __future__ import annotations`, PEP 604/585 types).
- `gigaevo/**` comments/docstrings are English; keep the new classes English.
- Hydra `_target_` instantiation, `# @package _global_` header on the new algorithm config.
- Tests: `PYTHONPATH=src .venv/bin/python -m pytest tests/`; test files `test_*.py`, grouping classes `TestXxx`.
- `factor_3d` (default) and exp11/12 resumes must remain byte-unchanged.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `num_inspirations = 2` (1 top + 1 random-other-cell) is the right default for MOEX-scale smoke | ShinkaEvolve/AlphaEvolve defaults | Low — CONTEXT locks "1-2"; a config knob, trivially tunable per run |
| A2 | Single-island `factor_3d` slate of 10 spans 10 distinct cells, so `min child_count` ≈ rarely-visited cell | Explore-signal ground truth | Low — verified single island (`islands.yaml:8`) + one-elite-per-cell archive; degrades gracefully if <10 cells occupied |
| A3 | Algorithm-group `factor_3d_roles` body overrides cross-group globals (`parent_selector`, `max_elites`, `mutation_operator`) | Hydra wiring | Medium — no in-repo precedent; **mitigated** by mandatory `--cfg job` gate + experiment-config fallback |
| A4 | Prepending role text into a copy of `mutation_context` renders acceptably in the prompt without a dedicated inspirations section | Prompt template plan | Low — agent renders the key verbatim; format is Claude's discretion; verifiable via `GIGAEVO_PROMPT_LOG_DIR` dumps |

**If any of A1-A4 prove wrong,** the fallback in the same section applies; none blocks the phase.

## Open Questions

1. **Family attribution under 2-parent crossover.** Each mutant has 2 lineage parents (exploit+explore). "Dominant family" needs a primary-parent convention.
   - Known: `parent_roles['exploit']` marks the primary parent (SEL-05).
   - Unclear: whether to trace family via exploit only, or count a mutant toward both families.
   - Recommendation: trace via **exploit** (the program being refined); document the choice in the smoke report so baseline and roles use the same rule.
2. **Cell coverage denominator under dynamic expansion.** `DynamicBehaviorSpace` grows the grid 10% on out-of-range values, so the 60-cell nominal can change.
   - Recommendation: report both raw occupied-cell count and coverage vs the current grid size; compare like-for-like between the two smoke runs (same seeds → same early expansion).
3. **Whether to also expose `num_top_k` vs `num_archive` inspirations separately (ShinkaEvolve-style).** For now a single `num_inspirations` (1 top + 1 random) is simpler; split only if Phase 2 archetypes need it.

## Security Domain

**Not applicable to this phase.** This is an internal, single-process research loop with no authentication, sessions, network endpoints, PII, or cryptography introduced. The one relevant threat surface — execution of LLM-generated candidate code — is already mitigated by the existing subprocess sandbox (`programs/stages/python_executors/`, `RLIMIT_AS` + timeouts + process-tree kill) and the AST leak-guard, **neither of which this phase touches**. Role metadata is plain strings/ids with no user-controlled injection into a trust boundary. No new ASVS category applies.

## Sources

### Primary (HIGH confidence) — in-repo code, read this session
- `evolution/mutation/parent_selector.py`, `base.py`, `context.py`, `constants.py` — selector ABC, MutationSpec, context keys
- `evolution/mutation/mutation_operator.py`, `llm/agents/mutation.py`, `llm/agents/factories.py` — operator + agent prompt build
- `evolution/engine/steady_state.py`, `core.py`, `mutation.py` — cached slate, `generate_mutations`, lineage side-effect
- `evolution/strategies/multi_island.py`, `island.py`, `elite_selectors.py`, `storage/archive_storage.py` — select_elites, WeightedEliteSelector, cells
- `programs/program.py` — Lineage.child_count, from_mutation_spec metadata copy, metadata serialization
- `programs/stages/mutation_context.py`, `prompts/__init__.py`, `prompts/fetcher.py`, `prompts/mutation/{user,system}.txt` — context writer, template fallback
- `config/{constants/evolution,constants/base,constants/islands,evolution/default,evolution/steady_state,algorithm/factor_3d,algorithm/_base,experiment/alpha_factors,llm/openrouter_gemini_flash}.yaml` — wiring
- `scripts/build_experiment.py`, `scripts/smoke_eval.py`, `scripts/diagnose_experiment.py` — Redis read + smoke patterns
- **Dry-run:** `run.py … max_elites_per_generation=10 --cfg job` — confirmed interpolation propagation
- `docs/factor_evolution_fitness_benchmarks.md` — field survey (fitness-focused; confirms parent-roles is a named proposal, §8.3)

### Secondary (MEDIUM-HIGH) — external, cited
- ShinkaEvolve: `arxiv.org/abs/2509.19349`, `arxiv.org/html/2509.19349v1`, `github.com/SakanaAI/ShinkaEvolve` (`shinka_small.yaml`) — weighted parent sampling, inspiration counts
- AlphaEvolve white paper: `storage.googleapis.com/deepmind-media/DeepMind.com/Blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/AlphaEvolve.pdf` — parent + inspirations sampling

## Metadata

**Confidence breakdown:**
- Integration map (selector→operator→prompt→metadata): **HIGH** — every hop read and line-referenced
- Explore-signal ground truth: **HIGH** — confirmed `child_count` exists, no cell-visit counter, single island
- Additive-only footprint: **HIGH** — config uses full dotted paths; no re-export/registry edit
- Hydra wiring: **HIGH** (mechanism dry-run-verified) with **MEDIUM** residual on algorithm-group precedence → mandatory `--cfg job` gate + fallback
- Smoke metrics: **HIGH** — Redis read pattern and metric definitions concrete
- ShinkaEvolve/AlphaEvolve defaults: **HIGH** — fetched from paper + repo config

**Research date:** 2026-07-17
**Valid until:** ~2026-08-17 (in-repo facts stable while `gigaevo` stays frozen; external paper defaults stable)
