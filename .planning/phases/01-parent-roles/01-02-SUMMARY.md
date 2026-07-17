---
phase: 01-parent-roles
plan: 02
status: complete
subsystem: infra
tags: [hydra, omegaconf, map-elites, config, parent-selection]

# Dependency graph
requires: []
provides:
  - "Hydra config algorithm=factor_3d_roles: RoleBasedParentSelector + RoleAwareLLMMutationOperator + max_elites_per_generation=10, inherits factor_3d"
  - "Verified precedence path for 01-04 smoke: algorithm-group override (NOT experiment-fallback)"
  - "Verified launch-recipe addition for 01-04: append '~parent_selector.num_parents' to remove merge-leftover kwarg"
affects: [01-04, smoke, launch scripts]

# Tech tracking
tech-stack:
  added: []
  patterns: ["algorithm-group config overriding cross-group globals (parent_selector/mutation_operator/max_elites_per_generation) via '# @package _global_' + defaults: [factor_3d, _self_]"]

key-files:
  created:
    - src/gigaevo_core/config/algorithm/factor_3d_roles.yaml
  modified: []

key-decisions:
  - "Precedence path: algorithm-group override works — experiment/factor_3d_roles.yaml fallback NOT created"
  - "01-04 smoke launch must append '~parent_selector.num_parents' (verified via --cfg job) OR 01-01 must add a tolerated num_parents param — OmegaConf dict-merge leaves num_parents from evolution/default.yaml inside the merged parent_selector node"

patterns-established:
  - "Additive algorithm variant config: inherit sibling via defaults: [<sibling>, _self_], override only cross-group globals in body"

requirements-completed: [SEL-03, SEL-04]

# Metrics
duration: 6min
completed: 2026-07-17
---

# Phase 1 Plan 02: Hydra config factor_3d_roles Summary

**New algorithm=factor_3d_roles Hydra config wires RoleBasedParentSelector + RoleAwareLLMMutationOperator on a 10-elite slate via algorithm-group override; default factor_3d and all 11 freeze-critical files byte-identical (GATES_OK).**

## Performance

- **Duration:** ~6 min
- **Started:** 2026-07-17T03:23:02Z
- **Completed:** 2026-07-17T03:28:36Z
- **Tasks:** 2/2
- **Files modified:** 1 created (src/gigaevo_core/config/algorithm/factor_3d_roles.yaml), 0 modified

## Accomplishments

- Created `src/gigaevo_core/config/algorithm/factor_3d_roles.yaml` (35 lines): inherits factor_3d via `defaults: [factor_3d, _self_]` (behavior_space/islands/evolution_strategy NOT duplicated), overrides `max_elites_per_generation: 10` (SEL-03, pair space C(5,2)=10 → C(10,2)=45), `parent_selector` → `gigaevo.evolution.mutation.parent_selector.RoleBasedParentSelector` (full dotted path, SEL-01/SEL-02), `mutation_operator` → `gigaevo.evolution.mutation.role_operator.RoleAwareLLMMutationOperator` with the complete default ref set and `mutation_mode: ${mutation_mode}` kept (rewrite, Pitfall 4 / T-1-06).
- Gate 1 (composition) PASSED on the primary path; Gate 2 (freeze) PASSED: `git diff --quiet` exit 0 on all 11 freeze-critical files.

## Precedence Path (input contract for 01-04)

**algorithm-group override WON. Fallback `experiment/factor_3d_roles.yaml` was NOT needed and NOT created.**

01-04 smoke launches with `experiment=alpha_factors algorithm=factor_3d_roles` (not `experiment=factor_3d_roles`). **Required addition:** append the override `'~parent_selector.num_parents'` (quoted) — see Issues Encountered.

## Acceptance Evidence (`--cfg job` key lines)

Command: `PYTHONPATH=src <venv-python> src/gigaevo_core/run.py problem.name=alpha_factors problem.dir="$PWD/src/alpha_factors" experiment=alpha_factors algorithm=factor_3d_roles --cfg job`

```yaml
max_elites_per_generation: 10        # line 14 (global; engine_config interpolates it)
parent_selector:                      # lines 83-89
  _target_: gigaevo.evolution.mutation.parent_selector.RoleBasedParentSelector
  num_parents: ${num_parents}         # merge leftover from evolution/default.yaml — see Issues
  fitness_key: ${primary_key}
  fitness_key_higher_is_better: ${higher_is_better}
  num_inspirations: 2
  lambda_: 10.0
mutation_operator:                    # lines 139-147
  _target_: gigaevo.evolution.mutation.role_operator.RoleAwareLLMMutationOperator
  llm_wrapper: ${ref:llm}
  mutation_mode: ${mutation_mode}
  problem_context: ${problem_context}
  strip_comments_and_docstrings: ${strip_comments_and_docstrings}
  prompts_dir: ${prompts.dir}
  prompt_fetcher: ${prompt_fetcher}
  num_inspirations: 2
```

- No `AllCombinationsParentSelector` and no `max_elites_per_generation: 5` anywhere in the output.
- Freeze gate: `git diff --quiet --` exit 0 on: config/algorithm/factor_3d.yaml, config/algorithm/_base.yaml, config/constants/evolution.yaml, config/evolution/default.yaml, config/evolution/steady_state.yaml, gigaevo/evolution/mutation/mutation_operator.py, gigaevo/llm/agents/mutation.py, gigaevo/evolution/engine/steady_state.py, gigaevo/evolution/engine/core.py, gigaevo/evolution/engine/mutation.py, gigaevo/prompts/mutation/. Combined verify printed `GATES_OK`.
- Zero deletions in git status; zero untracked leftovers.

## Task Commits

1. **Task 1: Create config/algorithm/factor_3d_roles.yaml** - `fb0bedc` (feat)
2. **Task 2: Composition gate + freeze gate + fallback** - verification-only, no file changes (gates passed on primary path; fallback file not created, so nothing to commit)

## Files Created/Modified

- `src/gigaevo_core/config/algorithm/factor_3d_roles.yaml` - New Hydra algorithm config: role-structured parent selection on a 10-elite slate, inherits factor_3d, overrides three cross-group globals with full dotted `_target_` paths.

## Decisions Made

- Precedence: algorithm-group body override confirmed sufficient (RESEARCH assumption A3 resolved positive); experiment-fallback path retired for this phase.
- Family-attribution / selector API decisions belong to 01-01; this plan wrote the `_target_` strings exactly as 01-01's plan names them.

## Deviations from Plan

**No file-level deviations — plan executed as written** (one config created; no fallback needed; no other file touched).

Environment adaptation (not a rule deviation): verify commands used the absolute main-repo interpreter `/mnt/.../evolve_alpha/.venv/bin/python` because the worktree has no `.venv` — per orchestrator environment instructions; command semantics unchanged.

## Issues Encountered

**Merge-leftover `num_parents` inside the composed `parent_selector` node (heads-up for 01-01/01-04).**
- **What:** OmegaConf recursive dict-merge preserves keys not overridden: `evolution/default.yaml` defines `parent_selector.num_parents: ${num_parents}`, and the factor_3d_roles body replaces `_target_` + adds its own keys but cannot delete `num_parents` (YAML body merges have no key-deletion). The composed node therefore carries `num_parents: ${num_parents}` (=2).
- **Why it matters:** `run.py:29` does `instantiate(cfg, recursive=True)` on the whole config, so Hydra will pass `num_parents=2` as a constructor kwarg to `RoleBasedParentSelector`. Plan 01-01 declares the constructor WITHOUT `num_parents` (`fitness_key, fitness_key_higher_is_better, num_inspirations, lambda_`) → `TypeError: unexpected keyword argument 'num_parents'` at 01-04 launch unless handled.
- **Verified mitigation (zero file changes):** append `'~parent_selector.num_parents'` to the launch command. Tested via `--cfg job`: with the deletion override the composed node is clean (only `_target_`, fitness_key, fitness_key_higher_is_better, num_inspirations, lambda_). Exit 0.
- **Alternative:** 01-01 adds a tolerated `num_parents: int = 2` (ignored) constructor param — then the CLI deletion is unnecessary. Whichever lands first, 01-04's smoke command must be consistent with it.
- **Not fixed here:** out of this plan's file scope (hard constraint: only factor_3d_roles.yaml); does not affect this plan's gates (`--cfg job` does not instantiate).

## Cross-plan note (expected, not a stub)

The config's `_target_` strings reference classes shipped by sibling plan 01-01 (`RoleBasedParentSelector` in `parent_selector.py`, `RoleAwareLLMMutationOperator` in new `role_operator.py`). They do not exist in this worktree; `--cfg job` composes YAML without importing targets, so the gates are valid. Instantiation is first exercised in 01-04 after both plans merge.

## User Setup Required

None - no external service configuration required (no Redis, no LLM key needed for composition gates).

## Next Phase Readiness

- `algorithm=factor_3d_roles` composes correctly for the 01-04 smoke; `factor_3d` and exp11/12 resume surface byte-intact (ROADMAP criterion 1).
- Pool 10 / pair space 45 wired at config level (ROADMAP criterion 3 foundation; runtime numbers confirmed in 01-04).
- 01-04 launch contract: `experiment=alpha_factors algorithm=factor_3d_roles '~parent_selector.num_parents'` (unless 01-01 tolerates the kwarg).

## Self-Check: PASSED

- FOUND: src/gigaevo_core/config/algorithm/factor_3d_roles.yaml
- FOUND: .planning/phases/01-parent-roles/01-02-SUMMARY.md
- CONFIRMED ABSENT (correct): src/gigaevo_core/config/experiment/factor_3d_roles.yaml (fallback not needed)
- FOUND commit: fb0bedc
- factor_3d.yaml byte-identical to HEAD; zero deletions in git status

---
*Phase: 01-parent-roles*
*Completed: 2026-07-17*
