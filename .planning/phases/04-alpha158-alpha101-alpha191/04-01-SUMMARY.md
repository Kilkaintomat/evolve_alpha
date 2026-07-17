---
phase: 04-alpha158-alpha101-alpha191
plan: 01
subsystem: testing
tags: [numpy, pandas, alpha158, alpha101, alpha191, operators, seed-pools, tdd, qlib, gtja]

# Dependency graph
requires:
  - phase: 03 (foundation contour)
    provides: alpha_factors/helper.py operator library + initial_programs seed contract (reused, untouched)
provides:
  - 18 new causal NaN-safe operators in seed_pools.ops (COVARIANCE, SIGNEDPOWER, PRODUCT, SLOPE_T, RSQUARE_T, RESI_T, QUANTILE, GREATER, LESS, IMAX, IMIN, SMA_CN, WMA_CN, COUNT, SUMIF, HIGHDAY, LOWDAY, REGRESI)
  - per-operator unit tests with hand-computed references (tests/test_pool_operators.py)
  - seed_pools.manifest subset-selection mechanism (write_manifest + select) — the SEED-04 subset interface
provides-package: src/seed_pools/ (importable namespace on the evolution sys.path)
affects: [04-02 (Alpha158 generator), 04-03 (Alpha101 generator), 04-04 (Alpha191 generator), 04-05 (transfer-validation harness)]

# Tech tracking
tech-stack:
  added: []  # no new packages — numpy 2.5.0 / pandas 2.2.2 / scipy 1.18.0 already pinned
  patterns:
    - "New operators live in a separate seed_pools.ops module, NOT helper.py, so the evolution DSL vocabulary stays byte-identical (exp11/12 comparability)"
    - "One hand-computed unit test per operator; convention-critical ops verified against a small deterministic array, never against the operator itself"

key-files:
  created:
    - src/seed_pools/__init__.py
    - src/seed_pools/ops.py
    - src/seed_pools/manifest.py
    - tests/test_pool_operators.py
  modified: []

key-decisions:
  - "New ops go in src/seed_pools/ops.py (not helper.py) to keep the mutation-LLM DSL byte-identical — SEED-04 invariant"
  - "IMAX/IMIN use the qlib index-inside-window convention (np.nanargmax); HIGHDAY/LOWDAY use the GTJA bars-since-extreme convention — two distinct conventions, each pinned by a hand-computed test (Pitfall 7)"
  - "SMA_CN is the true past-only recursion Y_t=(m*x_t+(n-m)*Y_{t-1})/n, not ewm(span=2n-1) (Pitfall 2)"
  - "REGRESI computed via vectorized rolling cov/var (residual at the current bar); WMA_CN uses normalized 0.9**i weights with the newest bar weighing most"
  - "manifest.select() resolves paths only inside src/seed_pools/<pool>/; activation-by-copy is a deferred phase"

patterns-established:
  - "seed_pools.ops mirrors the helper.py contract: trailing/causal, NaN-safe, _mp min-periods helper, one-line imperative docstrings, __all__"
  - "manifest index.json schema {pool, count, files(sorted)} + select(None|list|str-prefix) for deferred subset activation"

requirements-completed: [SEED-04]

# Metrics
duration: ~11min
completed: 2026-07-17
---

# Phase 4 Plan 01: Operator Foundation for the Alpha158/101/191 Pools Summary

**18 causal NaN-safe operators (seed_pools.ops) with one hand-computed unit test each, plus the SEED-04 subset-selection manifest — helper.py, initial_programs/ and gigaevo_core/ left byte-identical.**

## Performance

- **Duration:** ~11 min
- **Started:** 2026-07-17T05:15:00+03:00
- **Completed:** 2026-07-17T05:26:00+03:00
- **Tasks:** 3
- **Files modified:** 4 (all created; 0 existing source files changed)

## Accomplishments
- `src/seed_pools/ops.py` (173 lines) — the 18 operators the three formula libraries need beyond `helper.py`, all trailing/past-only and NaN-safe, styled exactly like `helper.py` (`_mp`, `.rolling(..., min_periods=_mp)`, `.apply(raw=True)`, one-line docstrings, `__all__`).
- `tests/test_pool_operators.py` — 18 focused tests (one per operator). Convention-critical operators (IMAX/IMIN, HIGHDAY/LOWDAY, SMA_CN, WMA_CN, SIGNEDPOWER, SLOPE_T/RSQUARE_T/RESI_T) are checked against hand-computed expectations on small deterministic arrays. `18 passed`.
- `src/seed_pools/manifest.py` — the SEED-04 subset-selection mechanism: `write_manifest(pool, files)` emits a deterministic `index.json`, `select(pool, subset)` resolves `None`/list-of-basenames/string-prefix to file paths inside `src/seed_pools/<pool>/`.
- SEED-04 invariant proven: `git diff` over `helper.py`, `initial_programs/` (60 seeds intact) and `gigaevo_core/` is empty.

## Task Commits

Each task committed atomically (TDD RED → GREEN across Tasks 1–2):

1. **Task 1: Operator unit tests (RED)** - `460fad5` (test) — 18 failing tests, collection errors because `seed_pools.ops` did not exist yet
2. **Task 2: ops.py implementation (GREEN)** - `5476729` (feat) — 18 operators + package `__init__.py`; all tests green
3. **Task 3: subset-selection manifest** - `c7617b2` (feat) — `write_manifest` + `select`

_TDD gate compliance: `test(...)` commit (460fad5) precedes the `feat(...)` GREEN commit (5476729). No REFACTOR commit was needed (implementation was clean on first green)._

## Files Created/Modified
- `src/seed_pools/__init__.py` - one-line package docstring (namespace on the evolution sys.path)
- `src/seed_pools/ops.py` - 18 causal operators (COVARIANCE … REGRESI) + `_mp`, `_reg_on_time`, `_sma_recur` helpers
- `src/seed_pools/manifest.py` - `write_manifest(pool, files)` and `select(pool, subset)` (SEED-04 subset interface)
- `tests/test_pool_operators.py` - one unit test per operator, hand-computed references for convention-critical ops

## Decisions Made
- **Separate module, not helper.py.** Operators live in `seed_pools.ops` so the LLM-facing operator vocabulary in `helper.py` stays byte-identical (exp11/12 comparability, SEED-04).
- **Two distinct extreme-index conventions.** `IMAX`/`IMIN` return the index inside the window (`np.nanargmax`, qlib IdxMax); `HIGHDAY`/`LOWDAY` return bars-since-extreme (GTJA). The same array `[3,5,2,1,4]` yields IMAX=1 vs HIGHDAY=3 and IMIN=3 vs LOWDAY=1, so the tests pin both conventions (Pitfall 7).
- **SMA_CN recursion, not EMA.** Implemented `Y_t=(m*x_t+(n-m)*Y_{t-1})/n` as an explicit past-only per-column recursion seeded with the first valid value; a constant series is a fixed point, and the recursion stays causal (passes prefix-replay). Deliberately NOT `ewm(span=2n-1)` (Pitfall 2).
- **REGRESI via rolling moments.** Residual of y on x at the current bar = `(y - mean_y) - beta*(x - mean_x)` with `beta = rolling_cov/rolling_var`, fully vectorized (y=2x → residual 0).

## Deviations from Plan

None - plan executed exactly as written. Tasks, files, verifications and acceptance criteria all matched the plan; no bugs, missing functionality, or blocking issues were encountered (deviation Rules 1–4 not triggered).

## Issues Encountered
- **No `.venv` in the worktree (environment, not a code issue).** Git worktrees only check out tracked files, and `.venv/` is gitignored, so the plan's literal `PYTHONPATH=src .venv/bin/python …` command has no interpreter inside the worktree. Resolved by invoking the main repo's venv by absolute path with `PYTHONPATH` pointed at the worktree `src` (`PYTHONPATH=<worktree>/src /…/evolve_alpha/.venv/bin/python`). A `.venv` symlink was briefly created and then removed after confirming it is not covered by the `.venv/` (dir-only) gitignore rule and would show as untracked; nothing was left in the worktree (`git status` clean besides the tracked commits). Same results as the literal command; no code or test change required.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- The operator kit is complete and importable via `from seed_pools.ops import …` on the evolution `sys.path` — Waves 2–4 (Alpha158/101/191 generators) can now port formulas using these ops plus `helper.py`.
- The `manifest.write_manifest`/`select` contract is ready for the generators (they call `write_manifest` after emitting files) and for the deferred activation-by-copy phase.
- No blockers. `scipy` was available but not needed (regression ops are hand-rolled numpy OLS, matching the plan's "hand-rolled is fine").

## Self-Check: PASSED

- Files verified present: `src/seed_pools/__init__.py`, `src/seed_pools/ops.py`, `src/seed_pools/manifest.py`, `tests/test_pool_operators.py`
- Commits verified in log: `460fad5` (test), `5476729` (feat ops), `c7617b2` (feat manifest)
- Tests: `18 passed`; `len(seed_pools.ops.__all__) == 18`; SEED-04 invariant diff empty

---
*Phase: 04-alpha158-alpha101-alpha191*
*Completed: 2026-07-17*
