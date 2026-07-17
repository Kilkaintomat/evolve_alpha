---
phase: 04-alpha158-alpha101-alpha191
plan: 03
subsystem: seed-pools
tags: [alpha101, kakushadze, worldquant, formulaic-alpha, seed-factors, moex, leakcheck]

# Dependency graph
requires:
  - phase: 04-01
    provides: "src/seed_pools/{ops.py (COVARIANCE/SIGNEDPOWER/PRODUCT/GREATER/LESS), manifest.py (write_manifest/select), __init__.py}"
provides:
  - "src/seed_pools/alpha101/: 101 Kakushadze (2016) formulaic-alpha seed files (82 computable + 19 documented inapplicable stubs)"
  - "scripts/gen_alpha101.py: parametric generator (render/sanitise/double-gate self-check/manifest/--smoke)"
  - "src/seed_pools/alpha101/index.json: pool manifest, count=101, inapplicable=[48,56,58,59,63,67,69,70,76,79,80,82,87,89,90,91,93,97,100]"
affects: [04-05, seed-pool-validation-harness, alpha101-cross-check]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "One seed file per formula in src/seed_pools/alpha101/ (NOT initial_programs/ — no auto-activation as live evolution seeds)"
    - "Inapplicable formulas emitted as documented all-NaN stubs (module docstring names the missing field + phrase inapplicable-missing-field), classified by the harness, never execution errors"
    - "Generator auto-derives per-seed imports by scanning the body for operator tokens; build-time double-gate self-check refuses to write any seed that would trip DANGEROUS_PATTERNS"

key-files:
  created:
    - scripts/gen_alpha101.py
    - src/seed_pools/alpha101/__init__.py
    - src/seed_pools/alpha101/index.json
    - "src/seed_pools/alpha101/seed_a101_001.py .. seed_a101_101.py (101 files)"
  modified: []

key-decisions:
  - "Correlation windows < 5 inlined as x.rolling(w, min_periods=w).corr(y) because shared TS_CORR floors min_periods at 5 and pandas raises when min_periods>window (#15,#45,#75,#77,#96,#98)"
  - "Alpha#29 window-1 sum()/product() collapsed to identity (rolling(1,min_periods=2) raises); mathematically equivalent"
  - "returns = close.pct_change(fill_method=None): strict close-to-close (no forward-fill across non-trading gaps), also silences pandas deprecation"
  - "index.json inapplicable field added by reading back write_manifest output (shared manifest.py kept byte-identical / out of this plan's file scope)"

patterns-established:
  - "Pattern: paper formula -> record {num, verbatim formula (docstring), Data line, fields, pre lines, ret, Russian gloss}; render floors non-integer windows, maps operators to helper/ops, cites Alpha#N (Kakushadze 2016)"
  - "Pattern: --smoke N runs a tricky-path-first sample of computable seeds through the Stage-2 leakcheck (static scan + prefix replay) plus every stub (execute-only)"

requirements-completed: [SEED-02]

# Metrics
duration: 37min
completed: 2026-07-17
---

# Phase 4 Plan 03: Alpha101 Seed Pool Summary

**All 101 Kakushadze (2016, arXiv:1601.00991) formulaic alphas ported to the MOEX panel as `entrypoint(panel)` seeds — 82 computable on OHLCV+vwap+adv (adv{d}=TS_MEAN(value,d), returns=close.pct_change()) and 19 documented inapplicable-missing-field stubs (18 industry + 1 cap), all citing the source and clean on both static gates.**

## Performance

- **Duration:** ~37 min
- **Started:** 2026-07-17T02:31:00Z
- **Completed:** 2026-07-17T03:08:03Z
- **Tasks:** 3
- **Files created:** 104 (generator + package init + 101 seeds + index.json)

## Accomplishments
- `scripts/gen_alpha101.py`: self-contained parametric generator with `_render`/`_sanitise_doc`/`_assert_clean` (build-time double-gate) machinery, an 82-row formula table transcribed verbatim from Appendix A, a 19-row stub table, manifest emission, and a `--smoke N` leakcheck mode.
- 82 computable seeds: operators mapped per the paper glossary (rank->RANK, delay->SHIFT, correlation->TS_CORR, covariance->ops.COVARIANCE, signedpower->ops.SIGNEDPOWER, product->ops.PRODUCT, min/max->TS_MIN/TS_MAX time-series, greater/less pair->ops.GREATER/LESS), non-integer windows floored, `adv{d}=TS_MEAN(panel["value"],d)`, `returns=close.pct_change(fill_method=None)`.
- 19 inapplicable stubs (industry `[48,58,59,63,67,69,70,76,79,80,82,87,89,90,91,93,97,100]` + cap `[56]`): valid seeds returning an all-NaN wide frame, docstring names the missing field and the phrase `inapplicable-missing-field`.
- All 101 cite `Alpha#N (Kakushadze 2016)`, pass `leakcheck.scan_source` (case-sensitive) and `DANGEROUS_PATTERNS` (IGNORECASE); `--smoke 12` is causal on the real TRAIN panel and every stub executes; contour (`helper.py`, `initial_programs/`, `gigaevo_core/`) and sibling plans (alpha158/alpha191) untouched.

## Task Commits

Each task was committed atomically:

1. **Task 1: Generator + computable formulas #1–#41** - `8253226` (feat)
2. **Task 2: Computable formulas #42–#101 (82 real seeds total)** - `6da005b` (feat)
3. **Task 3: 19 inapplicable stubs + manifest + smoke** - `cdb545c` (feat)

**Plan metadata:** committed separately with this SUMMARY.

## Files Created/Modified
- `scripts/gen_alpha101.py` - Alpha101 generator: formula/stub tables, render + import auto-derivation, build-time static-gate self-check, manifest + `--smoke`.
- `src/seed_pools/alpha101/__init__.py` - one-line package docstring.
- `src/seed_pools/alpha101/seed_a101_001.py … seed_a101_101.py` - 101 seed factors (82 computable + 19 stubs).
- `src/seed_pools/alpha101/index.json` - manifest: `count=101`, `inapplicable=[…19 numbers…]`.

## Decisions Made
- **Small-window correlations inlined.** The shared `helper.TS_CORR` floors `min_periods=max(5,…)`; pandas 2.2.2 raises `min_periods > window`. Formulas with correlation windows 2–4 (#15,#45,#75,#77,#96,#98) call `x.rolling(w, min_periods=w).corr(y, pairwise=False)` inline (still trailing/causal, still clean on both gates), preserving the paper's exact window.
- **Window-1 aggregations collapsed.** Alpha#29's `sum(x,1)`/`product(x,1)` (identity over one bar) would trigger the same `min_periods>window` error; emitted as the operand directly.
- **Strict returns.** `close.pct_change(fill_method=None)` avoids forward-filling stale prices across non-trading gaps and removes the pandas `pct_change` FutureWarning.
- **manifest.py untouched.** `write_manifest` writes the base index.json; the generator reads it back and adds the `inapplicable` list, keeping the shared 04-01 module out of this plan's edit scope.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Correlation/aggregation windows below the operators' min_periods floor crash pandas**
- **Found during:** Task 1 (empirically verified before writing formulas) and Task 2.
- **Issue:** `helper.TS_CORR` uses `min_periods=max(5,…)`; `TS_SUM`/`PRODUCT` floor at 2. pandas 2.2.2 raises `ValueError: min_periods must be <= window`. Alpha101 uses correlation windows 2–4 (#15,#45,#75,#77,#96,#98) and window-1 sum/product (#29), which would make those `entrypoint` calls raise.
- **Fix:** Inlined `x.rolling(w, min_periods=w).corr(y, pairwise=False)` for the six sub-5 correlations (trailing/causal, no operator change); collapsed the window-1 sum/product in #29 to identity. Both documented with Russian comments in the generated seeds.
- **Verification:** all 82 computable seeds execute and pass prefix-replay on a synthetic panel; `--smoke 12` (which samples #15,#45,#75,#77,#96,#98) is causal on the real TRAIN panel.
- **Committed in:** `8253226` (#15,#29), `6da005b` (#45,#75,#77,#96,#98).

**2. [Rule 2 - Correctness] returns=close.pct_change(fill_method=None)**
- **Found during:** Task 3 (`--smoke 12` on the real panel surfaced the pandas FutureWarning).
- **Issue:** the default `fill_method='pad'` forward-fills NaNs before differencing, carrying stale prices across non-trading bars (weakens close-to-close fidelity) and is deprecated.
- **Fix:** all `r = c.pct_change(fill_method=None)` in the returns-using formulas; regenerated the 11 affected computable seeds.
- **Verification:** `--smoke 12 -W error::FutureWarning` exits 0 with no warning; seeds remain causal.
- **Committed in:** `cdb545c`.

---

**Total deviations:** 2 auto-fixed (1 blocking, 1 correctness).
**Impact on plan:** Both necessary for the seeds to execute cleanly and match the paper's close-to-close returns; the paper's formulas, windows, and operator semantics are otherwise preserved verbatim. No scope creep.

## Known Stubs

**Intentional and by design (plan Task 3 / RESEARCH §Generation Strategy p.3).** 19 formulas need fields absent from the MOEX panel and are emitted as documented `inapplicable-missing-field` stubs (valid seeds, all-NaN wide frame, docstring names the field + formula number):

| Type | Formulas | Missing field | Resolves in |
|------|----------|---------------|-------------|
| industry-neutralised | 48,58,59,63,67,69,70,76,79,80,82,87,89,90,91,93,97,100 | industry classification | 04-05 harness classifies (optional demean-adaptation left as future user option) |
| market-cap | 56 | market cap | 04-05 harness classifies |

These are listed in `index.json` under `inapplicable` and are not execution errors. No unintended stubs (hardcoded empty UI data, placeholder text, etc.) were introduced.

## Issues Encountered
- Worktree has no `data/panel/` (gitignored); `--smoke` requires the panel. Run it with `ALPHA_PANEL_DIR=<repo>/data/panel` (the `.env` value); the committed script stays environment-agnostic like `smoke_eval.py`.

## Next Phase Readiness
- Alpha101 pool complete and gate-clean; ready for the 04-05 transfer-validation harness (per-formula verdict + sample cross-check vs a ported reference), which will empirically classify the 19 stubs and spot-check computable values.
- Formulas grounded in a fetched copy of arXiv:1601.00991 (Appendix A read directly); confidence high, no low-confidence provenance flags needed.

## Self-Check: PASSED
- Created files verified on disk: `scripts/gen_alpha101.py`, `src/seed_pools/alpha101/__init__.py`, `src/seed_pools/alpha101/index.json`, 101 × `seed_a101_*.py`.
- Commits verified in git log: `8253226`, `6da005b`, `cdb545c`.
- Gates: `scan_source` clean (101 files), `DANGEROUS_PATTERNS` IGNORECASE `dangerous-clean`, `--smoke 12` exit 0, contour + sibling plans untouched.

---
*Phase: 04-alpha158-alpha101-alpha191*
*Completed: 2026-07-17*
