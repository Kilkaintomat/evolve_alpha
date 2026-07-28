---
phase: quick/260728-ij3
plan: 01
status: complete
subsystem: gigaevo-engine
tags: [redis-storage, dag-cache, stage-results, archive-corruption, regression-test, core-v1-deviation]

# Dependency graph
requires:
  - commit: 43762b6 (perf(gigaevo-storage): drop oversized stage outputs before Redis persist)
    provides: _trim_stage_outputs and _MAX_PERSIST_OUTPUT_BYTES, the payload reduction this fix preserves
provides:
  - "_drop_oversized_stage_results: an oversized stage result is deleted from the persisted payload, so it can never be read back as a DAG cache hit"
  - "Stage.wired_inputs: the InputsModel fields that have a DAG producer, filled by DAGAutomata.build"
  - "MissingContextInputError: CallProgramFunction refuses to call a candidate with 0 arguments when a wired context is None"
  - "tests/test_gigaevo_trimmed_stage_cache.py: 7 tests pinning both contracts"
affects: [any future exp_NN run resumed or epoch-refreshed against Redis, stage-2 archive exports]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Absence as the un-run signal: a persisted stage result is either complete or missing, never present-but-empty"
    - "Topology-carried wiring facts: a Stage learns from DAGAutomata.build which inputs have a producer, because _normalize_inputs erases that difference"

key-files:
  created:
    - tests/test_gigaevo_trimmed_stage_cache.py
  modified:
    - src/gigaevo_core/gigaevo/database/redis_program_storage.py
    - src/gigaevo_core/gigaevo/programs/stages/base.py
    - src/gigaevo_core/gigaevo/programs/dag/automata.py
    - src/gigaevo_core/gigaevo/programs/stages/python_executors/execution.py

key-decisions:
  - "Drop the whole stage-result entry rather than mark it trimmed: a missing entry already means un-run everywhere in the engine, and dag.py:_run_internal seeds it as PENDING, so no reader needed a change"
  - "_MAX_PERSIST_OUTPUT_BYTES stays at 2 MB: the 13 MB to 1 MB per-program payload reduction from 43762b6 is preserved and asserted by test"
  - "Stage.wired_inputs is a set of input names only, with no producer names: the guard message identifies the consuming stage and the input, and describes the producer generically"
  - "Frozen-layer deviation accepted: four files under src/gigaevo_core/ are edited because the defect is in engine persistence and DAG scheduling, unreachable from a problem plugin or Hydra config"

patterns-established:
  - "Engine regression tests run in process against the real serialization path (to_dict, _dumps, _loads, from_dict) with no Redis and no skipif marker"

requirements-completed: [QUICK-260728-ij3]

# Metrics
duration: ~15min
completed: 2026-07-28
---

# Quick 260728-ij3: Fix archive corruption from trimmed stage outputs Summary

**A stage output trimmed for Redis no longer counts as a DAG cache hit: the storage layer deletes the oversized entry whole, the refreshed program re-runs AddContext, and CallProgramFunction raises MissingContextInputError instead of calling the candidate with 0 arguments.**

## Performance

- Duration: about 15 minutes, 3 tasks, 5 files.
- Test suite runtime unchanged at roughly 33 s.

## What Was Built

### Task 1: regression test (commit 75af20c)

`tests/test_gigaevo_trimmed_stage_cache.py`, 7 tests, no Redis and no skip marker. It drives
the real serialization path in process: `Program.to_dict()`, `_drop_oversized_stage_results`,
`_dumps`, `_loads`, `Program.from_dict`, then `DAGAutomata.get_ready_stages`.

- `TestTrimmedStageOutputIsNotCached` (4 tests): an untouched result is still reported cached
  (control, so the following assertions prove trimming changed rather than caching), the
  oversized entry is absent from the persisted payload, the payload stays under 1 MB for a
  program whose in-memory output serializes above 3 MB, and the restored program puts
  `AddContext` in `ready_with_inputs` rather than `newly_cached`.
- `TestMissingWiredContextFailsLoudly` (3 tests): `wired_inputs == {"context"}` after
  `DAGAutomata.build`, `execute` returns FAILED with `error.type == "MissingContextInputError"`,
  and an unwired `CallProgramFunction` still returns `([], {})` from `_build_call`.

### Task 2: storage layer (commit f846827)

`_trim_stage_outputs` set `output = None` and left `status = COMPLETED`.
`_drop_oversized_stage_results` collects the keys whose serialized output exceeds
`_MAX_PERSIST_OUTPUT_BYTES` and pops them from the payload dict. Measurement stays inside a
per-entry `try`/`except`, so a serialization failure still cannot break a Redis write. Six call
sites renamed (`add`, `update`, `write_exclusive`, `atomic_state_transition`,
`fast_state_transition`, `batch_transition_state`). The comment block above the constant now
states the cache-hit contract and the 2026-07-24 incident instead of the old rationale.

### Task 3: missing-context guard (commit ab5920d)

Three additive edits.

- `Stage.__init__` gains `self.wired_inputs: set[str] = set()`, listed in the class docstring's
  public surface.
- `DAGAutomata.build` fills it from `incoming_by_input` right after that map is assembled.
  `DAGBlueprint.build()` instantiates every stage fresh per DAG, so concurrent runs share no
  Stage object.
- `CallProgramFunction._build_call` raises `MissingContextInputError(ValidationError)` when
  `"context" in self.wired_inputs and context is None`. `Stage.execute` converts the raise into
  a FAILED `ProgramStageResult` through `StageError.from_exception`, so no other plumbing
  changed. With no context edge, `wired_inputs` is empty and `entrypoint()` is still called with
  zero arguments.

## Verification

### Test output before the fix

Two runs, both against the committed test file.

1. Source files reverted to the pre-fix commit 67181de:

```
tests/test_gigaevo_trimmed_stage_cache.py:33: in <module>
    from gigaevo.database.redis_program_storage import (  # noqa: E402
E   ImportError: cannot import name '_drop_oversized_stage_results' from 'gigaevo.database.redis_program_storage'
ERROR tests/test_gigaevo_trimmed_stage_cache.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 3.12s
```

2. Post-fix names kept, pre-fix semantics restored (null the output instead of dropping the
entry, guard raise removed), so the failures are assertions rather than an import error:

```
>       assert result.error.type == "MissingContextInputError"
E       AssertionError: assert 'SubprocessError' == 'MissingContextInputError'

[CallProgramFunction] calling 'entrypoint' with 0 arg(s), 0 kwarg(s)
[CallProgramFunction] SubprocessError FAILED for 48f7bb37: exec_runner failed (exit=1)

FAILED tests/test_gigaevo_trimmed_stage_cache.py::TestTrimmedStageOutputIsNotCached::test_oversized_output_entry_is_dropped_from_payload
FAILED tests/test_gigaevo_trimmed_stage_cache.py::TestTrimmedStageOutputIsNotCached::test_trimmed_program_reschedules_the_stage
FAILED tests/test_gigaevo_trimmed_stage_cache.py::TestMissingWiredContextFailsLoudly::test_execute_fails_when_wired_context_is_none
3 failed, 4 passed in 3.55s
```

The captured stderr of run 2 reproduces the production failure verbatim: `exp_17_run.log:77513`
logs the same `SubprocessError FAILED for 6bdad0a3: exec_runner failed (exit=1)` after the
12:57:39 refresh reported `Stages CACHED (skipped execution): ['AddContext', ...]`.

### Test output after the fix

```
514 passed, 2 skipped, 57 warnings in 33.39s
```

### Remaining plan checks

| Check | Result |
|---|---|
| `grep -rn "_trim_stage_outputs" --include=*.py src/ tests/ scripts/` | no matches |
| `_MAX_PERSIST_OUTPUT_BYTES` | `2 * 1024 * 1024`, unchanged |
| `git diff --stat 67181de HEAD` | the 5 files in `files_modified`, 239 insertions, 27 deletions |
| Files under `src/alpha_factors/` or `src/alpha_factors_exp*` | none touched |
| `git diff --diff-filter=D` | no file deletions |

## Deviations from Plan

### 1. Baseline test count was 507, not 498

- Found during: the pre-change baseline run, before any edit.
- Issue: the plan and the orchestrator brief both state a baseline of 498 passed, 2 skipped.
  The working tree at commit 67181de reports 507 passed, 2 skipped.
- Action: none. No source file was changed to reach that number; the count is what the current
  tree produces. The success criterion "498 + N" is read as "baseline + 7", satisfied by
  514 passed, 2 skipped.

### 2. Guard message names the consuming stage, not the producing stage

- Found during: Task 3.
- Issue: the Task 1 behavior block asks the error message to name "both the context input and
  the producing stage", while the Task 3 action block and the `must_haves` define
  `Stage.wired_inputs` as a set of input names, which carries no producer names. The two cannot
  both hold without a second topology attribute.
- Action: `wired_inputs` stayed a `set[str]` as specified in `must_haves`. The message names the
  consuming stage (`CallProgramFunction`, from `self.stage_name`), the input (`context`), the
  reason (the producing stage has no usable output, dropped for persistence or failed), and the
  refused call (`entrypoint` with 0 arguments). The test asserts on `"context"` and
  `"CallProgramFunction"`.
- Files: `src/gigaevo_core/gigaevo/programs/stages/python_executors/execution.py`,
  `tests/test_gigaevo_trimmed_stage_cache.py`.

### 3. `git stash` round-trip replaced by per-file checkout

- Found during: verification step 2.
- Issue: the plan specifies `git stash` to prove the test fails on pre-fix code. The executor
  operating rules forbid every `git stash` subcommand, because the stash stack lives at
  `refs/stash` in the shared parent `.git` and is visible across all linked worktrees.
- Action: used `git checkout 67181de -- <4 source files>`, ran the test, then
  `git checkout HEAD -- <same files>`. Per-file checkout is the sanctioned reversible
  mechanism and touches no shared ref. A second, stronger proof was added on top (run 2 above),
  which shows assertion-level failures rather than an import error.

### 4. STATE.md and ROADMAP.md not updated

- Issue: `gsd-sdk` is not installed on PATH and not under `node_modules`, and this is a quick
  task rather than a phase plan. Running `state.advance-plan` would move the Phase 5 plan
  counter, which this work does not advance.
- Action: no state files were touched. The plan's `<output>` section asks only for this SUMMARY.

## Blast Radius Closed

The July 24 runs wrote sentinel metrics over accepted elites 492 / 455 / 415 times in
exp_17 / exp_18 / exp_19, the archive shrank on re-index (exp_17 from 17 cells to 8, exp_19 from
19 to 10), and exp_19 ran 32 consecutive stagnant epochs. After this fix a refreshed program
re-executes the stages whose outputs crossed 2 MB (AddContext, about 0.2 s) and keeps its
metrics. If a context still fails to arrive, the stage now fails as
`MissingContextInputError` with a message naming the cause, instead of an opaque `exit=1`.

## Threat Flags

None. The guard message names stage and input identifiers only, with no candidate code and no
data values, matching the `accept` disposition recorded for T-ij3-03.

## Known Stubs

None.

## Commits

| Commit | Type | Description |
|---|---|---|
| 75af20c | test | Regression test pinning the cache-hit contract and the missing-context guard |
| f846827 | fix | Drop oversized stage results whole instead of nulling their output |
| ab5920d | fix | Fail loudly when a wired context input arrives as None |

## Self-Check: PASSED

- `tests/test_gigaevo_trimmed_stage_cache.py` exists.
- Commits 75af20c, f846827, ab5920d exist in `git log`.
- Full suite: 514 passed, 2 skipped, 0 failed.
