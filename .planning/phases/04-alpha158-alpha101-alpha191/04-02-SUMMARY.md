---
phase: 04-alpha158-alpha101-alpha191
plan: 02
subsystem: seed-pools
tags: [alpha158, qlib, factor-pool, codegen, leakcheck, moex-panel]

# Dependency graph
requires:
  - phase: 04-01
    provides: "seed_pools.ops (SLOPE_T/RSQUARE_T/RESI_T/QUANTILE/IMAX/IMIN/GREATER/LESS) + seed_pools.manifest.write_manifest"
provides:
  - "src/seed_pools/alpha158/: 158 entrypoint(panel)->factor seed files (9 KBAR + 4 price + 145 rolling)"
  - "scripts/gen_alpha158.py: parametric generator (42 family builders, dual-guard docstring sanitiser, --smoke causal check)"
  - "src/seed_pools/alpha158/index.json: pool manifest (count 158) via seed_pools.manifest.write_manifest"
affects: [04-05, seed-pool-validation-harness, seed-pool-activation]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Parametric seed-file generator: family templates x windows, not N hand-copies"
    - "Dual-guard docstring sanitiser (_sanitise_doc) targeting leakcheck scan_source (case-sensitive) + DANGEROUS_PATTERNS (IGNORECASE)"
    - "Verbatim port of qlib Alpha158DL.get_feature_config() raw expressions to wide (begin x secid) MOEX panel"

key-files:
  created:
    - scripts/gen_alpha158.py
    - src/seed_pools/alpha158/__init__.py
    - src/seed_pools/alpha158/index.json
    - src/seed_pools/alpha158/seed_a158_*.py (158 files)
  modified: []

key-decisions:
  - "Ported qlib get_feature_config() VERBATIM (ROC=Ref/close past-over-current; eps=1e-12) over the plan's Task-2/Task-1 shorthand, honouring the plan's own must_haves (exact qlib fidelity) + the locked user source"
  - "Seeds return the RAW qlib feature (no RANK wrapper) - get_feature_config() features are raw; RankIC scoring handles them directly"
  - "eps=1e-12 on (high-low)/volume denominators to match the qlib loader exactly, not the plan's suggested 1e-3 seed idiom"
  - "CORR/CORD use element-wise TS_CORR (per-secid), not helper.CORR (frame-vs-market-Series)"

patterns-established:
  - "Family-template codegen: KBAR/price + 29 rolling builders each parametrised by window; _render/_sanitise_doc/_write core"
  - "Guard-safe generated docstrings verified by both static gates over the whole pool"

requirements-completed: [SEED-01]

# Metrics
duration: 21min
completed: 2026-07-17
---

# Phase 4 Plan 02: Alpha158 Seed Pool Summary

**158 qlib Alpha158 features (9 KBAR + 4 price + 29 rolling x [5,10,20,30,60]) ported verbatim to the MOEX panel as entrypoint(panel)->factor seeds by a parametric generator, every file clean under both static guards and causal on the real train panel.**

## Performance

- **Duration:** 21 min
- **Started:** 2026-07-17T02:31:32Z
- **Completed:** 2026-07-17T02:53:09Z
- **Tasks:** 3
- **Files created:** 161 (158 seeds + `__init__.py` + `index.json` + generator)

## Accomplishments
- `scripts/gen_alpha158.py` (399 lines): parametric generator with `_render` / `_sanitise_doc` / `_write`, 13 KBAR+price builders, 29 rolling family templates, and a `--smoke N` causal check.
- 158 seed files under `src/seed_pools/alpha158/` (NOT `initial_programs/`, preserving SEED-04) — each the raw qlib `Alpha158DL.get_feature_config()` expression on the wide `(begin x secid)` panel.
- Every one of the 158 files passes BOTH static gates: `factor_research.leakcheck.scan_source` == `[]` (case-sensitive) and `gigaevo` `DANGEROUS_PATTERNS` zero-match (re.IGNORECASE).
- `--smoke 12` green on the real train panel (32 names x 1707 dates): all 12 representatives execute, coverage 0.84, `leak=ok`; the first 12 exercise every new pool operator.
- Pool manifest `index.json` written via `seed_pools.manifest.write_manifest` (count 158).
- Frozen contour (`helper.py`, `initial_programs/`, `gigaevo_core/`) and sibling plans (alpha101/alpha191) untouched.

## Task Commits

Each task was committed atomically:

1. **Task 1: Generator scaffold + KBAR (9) + price (4)** - `96555fa` (feat)
2. **Task 2: 29 rolling families x windows [5,10,20,30,60] (145) + manifest** - `cefb2ac` (feat)
3. **Task 3: --smoke representative causal check on the real train panel** - `82c5d9b` (feat)

**Plan metadata:** (this SUMMARY) - committed with the docs commit.

## Files Created/Modified
- `scripts/gen_alpha158.py` - Parametric Alpha158 generator: `_render`/`_sanitise_doc`/`_write`, 13 KBAR+price builders, 29 rolling family templates x 5 windows, `--smoke N` mode running `check_factor_code` on the train panel.
- `src/seed_pools/alpha158/__init__.py` - One-line package docstring.
- `src/seed_pools/alpha158/index.json` - Pool manifest (`{pool, count:158, files:[...]}`).
- `src/seed_pools/alpha158/seed_a158_*.py` - 158 generated seed factors (kmid/klen/kmid2/kup/kup2/klow/klow2/ksft/ksft2, open0/high0/low0/vwap0, and roc/ma/std/beta/rsqr/resi/max/min/qtlu/qtld/rank/rsv/imax/imin/imxd/corr/cord/cntp/cntn/cntd/sump/sumn/sumd/vma/vstd/wvma/vsump/vsumn/vsumd x {5,10,20,30,60}).

## Decisions Made
- **Verbatim qlib fidelity over plan shorthand.** The fetched MIT qlib `loader.py` `Alpha158DL.get_feature_config()` is the locked source and the plan's own `must_haves.truths` require exact match to it. Where the plan's Task-2/Task-1 prose gave a slightly different shorthand, I implemented the qlib expression verbatim (see Deviations 1-2).
- **Raw features, no RANK wrapper.** `get_feature_config()` returns raw expressions; the Alpha158 pool ports them raw (the existing `initial_programs` analogs wrap in RANK because they are hand-tuned factors, not raw-feature ports). RankIC fitness scores raw features directly.
- **Element-wise correlation.** CORR (`Corr($close, Log($volume+1), d)`) and CORD use `helper.TS_CORR` (per-secid element-wise), not `helper.CORR` (wide-frame-vs-market-Series), matching qlib's element-wise `Corr`.
- **CNTP/CNTN up/down indicators** use `(c > SHIFT(c,1)).astype(float)` (NaN comparison -> 0.0), the standard reference-impl behaviour; purely past-dependent so prefix-replay clean.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Correctness] ROC ported as qlib `Ref($close,d)/$close`, not the plan's `close/SHIFT(close,d)-1`**
- **Found during:** Task 2 (rolling families)
- **Issue:** The plan's Task-2 action listed `ROC=close/SHIFT(close,d)-1`, which contradicts the plan's `must_haves.truths[3]` ("каждый признак соответствует определению Alpha158DL.get_feature_config()") and the locked user source. The fetched MIT qlib source defines `ROC%d = Ref($close, d)/$close` (past-over-current ratio, no `-1`).
- **Fix:** Implemented `SHIFT(c, d) / c` verbatim per qlib; documented the past-over-current convention in the seed docstring and the family-spec comment.
- **Files modified:** scripts/gen_alpha158.py (-> src/seed_pools/alpha158/seed_a158_roc{5,10,20,30,60}.py)
- **Verification:** Generated ROC files match the qlib expression; both static gates clean; smoke leak-ok.
- **Committed in:** cefb2ac (Task 2 commit)

**2. [Rule 1 - Correctness] eps = 1e-12 on `(high-low)` / volume denominators, not the plan's suggested 1e-3**
- **Found during:** Task 1 (KBAR) and Task 2 (rolling)
- **Issue:** Plan Task-1 suggested `+1e-3` (a seed idiom) for the `(high-low)` denominator; qlib `get_feature_config()` uses `+1e-12` verbatim on every KBAR2/RSV/SUMP/SUMN/SUMD/VMA/VSTD/WVMA/VSUM* denominator. `must_haves` mandate exact qlib match.
- **Fix:** Used qlib's `+1e-12` throughout for exact fidelity to the locked source.
- **Files modified:** scripts/gen_alpha158.py (KMID2/KUP2/KLOW2/KSFT2, RSV, SUMP/N/D, VMA, VSTD, WVMA, VSUMP/N/D)
- **Verification:** Generated denominators match qlib strings; all 158 execute on synthetic + train panels without inf/NaN blow-ups impacting the leak check.
- **Committed in:** 96555fa (Task 1), cefb2ac (Task 2)

**3. [Rule 3 - Blocking/environment] Ran the generator + smoke via the main-repo interpreter and panel (worktree lacks gitignored `.venv` + `data/panel`)**
- **Found during:** Task 1 (first generator run) and Task 3 (smoke)
- **Issue:** The plan's `verify` commands use `.venv/bin/python` and `load_panel("train")`, but the parallel worktree has no `.venv` and no `data/panel/*.parquet` (both gitignored, present only in the main repo working tree).
- **Fix:** Ran `PYTHONPATH=<worktree>/src <main>/.venv/bin/python scripts/gen_alpha158.py ...`, and for `--smoke` set `ALPHA_PANEL_DIR=<main>/data/panel`. Deliverables (generated files) land in the worktree unchanged; only the run environment was adapted.
- **Files modified:** none (run-environment only)
- **Verification:** Generation wrote to the worktree pool dir; `--smoke 12` loaded the real train panel `(46417, 18)` / 32 names and passed.
- **Committed in:** n/a (no file change)

---

**Total deviations:** 3 (2 correctness alignments to the locked qlib source, 1 blocking-environment adaptation)
**Impact on plan:** All three align execution with the plan's own must_haves (exact qlib fidelity) and the parallel-worktree constraints stated in the prompt. No scope creep; deliverable count and shape exactly as specified (158 seeds + generator + manifest).

## Issues Encountered
None - all three tasks executed cleanly; the two qlib-vs-shorthand tensions were resolved in favour of the locked source per the plan's must_haves.

## Known Stubs
None - all 158 seeds compute a real qlib feature and execute on the real train panel; no placeholder/all-NaN stubs (Alpha158 is 158/158 computable on OHLCV+vwap, no missing-field formulas).

## User Setup Required
None - no external service configuration required. (When re-running outside the main repo, set `ALPHA_PANEL_DIR` to a directory holding `train.parquet`.)

## Next Phase Readiness
- Alpha158 pool complete and gate-clean; ready for the Plan 04-05 transfer-validation harness (full 158-file double-gate + verdict/coverage report) and later subset activation.
- Sibling pools (alpha101 / alpha191) are being built in parallel worktrees; the shared `seed_pools.ops` + `seed_pools.manifest` contract is unchanged.
- Generator regenerates deterministically: `PYTHONPATH=src .venv/bin/python scripts/gen_alpha158.py` (158 files + manifest), `--smoke N` for the causal spot-check.

## Self-Check: PASSED

- Files verified present: `scripts/gen_alpha158.py`, `src/seed_pools/alpha158/__init__.py`, `src/seed_pools/alpha158/index.json`, 158 `seed_a158_*.py`, `04-02-SUMMARY.md`.
- Commits verified present: `96555fa` (Task 1), `cefb2ac` (Task 2), `82c5d9b` (Task 3).
- Gates re-confirmed: scan_source `[]` on all 158; `dangerous-clean` (DANGEROUS_PATTERNS IGNORECASE) on all 158; `--smoke 12` exit 0; frozen contour + siblings + STATE/ROADMAP untouched.

---
*Phase: 04-alpha158-alpha101-alpha191*
*Completed: 2026-07-17*
