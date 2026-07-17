---
phase: 04-alpha158-alpha101-alpha191
plan: 05
subsystem: seed-pools
tags: [validation-harness, leakcheck, dangerous-patterns, prefix-replay, cross-check, alpha158, alpha101, alpha191]

# Dependency graph
requires:
  - phase: 04-01
    provides: "seed_pools.ops + seed_pools.manifest.select (pool file resolution)"
  - phase: 04-02
    provides: "src/seed_pools/alpha158/ (158 seeds + index.json)"
  - phase: 04-03
    provides: "src/seed_pools/alpha101/ (101 seeds incl. 19 stubs + index.json)"
  - phase: 04-04
    provides: "src/seed_pools/alpha191/ (191 seeds + index.json) + alpha191_formula_inventory.md (confidence column)"
provides:
  - "scripts/validate_seed_pools.py: offline transfer harness (panel -> seed -> verdict -> double static gate + prefix-replay -> cross-check -> report)"
  - "experiments/seed_pools/validation_report.{json,md}: per-formula verdicts for all 450, both gates, cross-check diffs"
  - "experiments/seed_pools/cross_check_reference.json: frozen numeric reference values (27 formulas) from the uncommitted scratch reimplementation"
  - "tests/test_seed_pools.py: pytest smoke (25-seed sample, both gates + check_factor_code)"
affects: [seed-pool-activation, phase-verification]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Double static gate in one harness: leakcheck.check_factor_code (case-sensitive scan + prefix replay) + gigaevo DANGEROUS_PATTERNS compiled re.IGNORECASE per file"
    - "Verdict triage valid / high-NaN / inapplicable-missing-field with inf cells counted per formula and folded into coverage as dead cells"
    - "Cross-check via frozen numeric reference values (committed JSON) produced by a private uncommitted reimplementation — reference code never enters the repo"

key-files:
  created:
    - scripts/validate_seed_pools.py
    - tests/test_seed_pools.py
    - experiments/seed_pools/validation_report.json
    - experiments/seed_pools/validation_report.md
    - experiments/seed_pools/cross_check_reference.json
  modified: []

key-decisions:
  - "COVERAGE_MIN mirrored from alpha_factors.validate via the same env knob (ALPHA_COVERAGE_MIN, default 0.5) instead of importing the full fitness stack"
  - "inf cells neutralised to NaN for coverage/verdict and reported per formula as n_inf (orchestrator instruction: fold into verdict logic, they sit far below the high-NaN threshold)"
  - "leak_fail counted on applicable formulas only (stubs pass trivially); dangerous_fail counted on all 450 files"
  - "Reference port mirrors the frozen pool min_periods policy (disclosed in report meta) while reimplementing the mathematics independently (masked-moment corr/beta, shift-weight WMA, np.where conditionals)"
  - "Cross-check comparison on 5 fixed as-of dates (last train bars) with live names of each date (Pitfall 6); rank formulas verified for identical per-date universes"

patterns-established:
  - "Blocking exit-code contract: harness returns 1 on any error / leak_fail / dangerous_fail / cross-check divergence / count mismatch"
  - "Reference-values JSON as the committed cross-check carrier: scratch port stays private, plain harness runs stay reproducible"

requirements-completed: [SEED-05]

# Metrics
duration: 21min
completed: 2026-07-17
---

# Phase 4 Plan 05: Transfer-Validation Harness (blocking gate) Summary

**All 450 transferred formulas execute on the real train panel with zero errors — 417 valid + 14 high-NaN + 19 inapplicable-missing-field — both static gates (scan_source + DANGEROUS_PATTERNS IGNORECASE) and prefix-replay clean on every file, and a 27-formula reimplemented-reference cross-check (including ALL 15 low-confidence alpha191 inventory rows) agreeing at max rel diff 1.1e-10.**

## Performance

- **Duration:** ~21 min
- **Started:** 2026-07-17T04:00:03Z
- **Completed:** 2026-07-17T04:21:28Z
- **Tasks:** 3
- **Files created:** 5 (harness, tests, report json+md, reference json)
- **Full harness runtime:** ~2.1 min for 450 formulas (alpha158 54.5s / alpha101 24.5s / alpha191 47.1s) + cross-check

## Verdict Counts (the user's blocking requirement)

| pool | count | valid | high-NaN | inapplicable | errors | leak_fail | dangerous_fail |
|------|------:|------:|---------:|-------------:|-------:|----------:|---------------:|
| alpha158 | 158 | 158 | 0 | 0 | 0 | 0 | 0 |
| alpha101 | 101 | 78 | 4 | 19 | 0 | 0 | 0 |
| alpha191 | 191 | 181 | 10 | 0 | 0 | 0 | 0 |
| **totals** | **450** | **417** | **14** | **19** | **0** | **0** | **0** |

- Zero execution errors on all applicable formulas; zero fix-loop iterations needed — no seed or generator was edited.
- alpha191 high-NaN is exactly the 10 sparse rank-correlation formulas predicted by 04-04 (#36/#64/#74/#90/#105/#119/#130/#138/#141/#179, RESEARCH Pitfall 5).
- alpha101 high-NaN: #3, #92, #96, #98 (small-window correlation-of-ranks sparsity; executed and causal).
- alpha158 inf-cell counts match the orchestrator's independent verification exactly: corr5=6, cord5=4, corr10=1.
- 19 alpha101 stubs (18 industry + 1 cap #56) classified by name with reasons in the report.

## Accomplishments

- **Task 1 — harness** (`scripts/validate_seed_pools.py`, 391 lines): loads the train panel once (`load_panel("train", include_warmup=True)`, test partition never touched — grep-verified), iterates all pool files via `manifest.select`, executes each entrypoint, normalises to wide, computes coverage (validate.py convention) + live-cell NaN share + inf count, assigns the verdict, and runs BOTH gates per file: `check_factor_code` (static scan + prefix replay) and `DANGEROUS_PATTERNS` compiled `re.IGNORECASE` as gigaevo `ValidateCodeStage` does.
- **Task 2 — smoke + report**: `tests/test_seed_pools.py` (76 tests green in 1.4s: manifest counts + 25-seed sample x {scan_source==[], gate-2 zero-match, check_factor_code ok} on a synthetic full-column panel); harness emits `validation_report.{json,md}` with per-pool blocks, per-formula `leak_ok`/`dangerous_ok`, named inapplicable list, and the four accepted-convention notes.
- **Task 3 — cross-check + blocking gate**: private uncommitted scratch port (in the session scratchpad, never in the repo) reimplemented 27 formulas from the source mathematics (qlib feature config / Kakushadze Appendix A / GTJA report via the committed inventory interpretation) using independent code paths — masked-moment correlations and betas, explicit shift-weight WMA, np.where conditional chains. Reference values frozen into `cross_check_reference.json` (numbers + metadata only); the harness compares seeds against them on every run and fails the exit code on divergence. Result: 27/27 ok, max abs diff 6.4e-11 (a101_006), max rel diff 1.1e-10, all non-SMA within rtol 1e-3; no SMA_CN formula in the sample (excluded by design per Pitfall 2).

## Cross-check Sample

- alpha158 (6, exact): kmid, ma20, std20, roc10, rsv5, qtlu5 — bit-identical or 0.0 diff.
- alpha101 (6, exact): #6 (masked-moment corr, rel 1.1e-10), #12, #33 (rank), #41, #54, #101 — rest bit-identical.
- alpha191 (15 = ALL low-confidence inventory rows): #4, #30, #54, #55, #69, #127, #137, #143, #149, #165, #166, #172, #181, #183, #186 — all ok; #30 (moment-beta + shift-weight WMA vs helper REGBETA + rolling-dot) rel 7.2e-16.

## Task Commits

1. **Task 1: Harness with double static gate + prefix replay** - `1cd5bc0` (feat)
2. **Task 2: Smoke test (both gates) + full 450-formula report** - `c260363` (feat)
3. **Task 3: Reference cross-check + blocking final validation** - `d9b88a9` (feat)

## Files Created

- `scripts/validate_seed_pools.py` - offline transfer harness: panel -> seed -> verdict -> double static gate + prefix replay -> cross-check -> report; exit 1 on any failure class.
- `tests/test_seed_pools.py` - pytest smoke over a deterministic 25-seed sample (8/pool stride + one declared stub).
- `experiments/seed_pools/validation_report.json` - machine report: per-formula verdicts/coverage/nan_frac/n_inf/leak_ok/dangerous_ok, per-pool counters, named inapplicable list, cross_check block, notes.
- `experiments/seed_pools/validation_report.md` - human report with the same content as tables.
- `experiments/seed_pools/cross_check_reference.json` - frozen numeric reference values (27 formulas x 5 as-of dates x 32 names) + method/policy metadata.

## Decisions Made

- Verdict thresholds: `coverage >= 0.5` (mirrors `ALPHA_COVERAGE_MIN`) AND live-cell NaN share `<= 0.5`, per 04-RESEARCH §Validation Harness; stubs classified by their docstring marker, never executed-as-error.
- Reference independence boundary: mathematics reimplemented from the sources; the min_periods windowing policy deliberately mirrors the frozen pool convention (documented in the report meta) so availability masks align — otherwise rank-universe membership shifts would create spurious diffs unrelated to formula transfer (Pitfall 6).
- Cross-check protocol: 5 fixed as-of dates (2019-12-24 .. 2019-12-30, the last train bars), live names per date, cells finite on both sides; per-cell tolerance `|a-b| <= 1e-8 + 1e-3*|ref|`.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing critical piece] Committed `experiments/seed_pools/cross_check_reference.json` (not in the plan's files_modified list)**
- **Found during:** Task 3 design.
- **Issue:** The plan's Task-3 verify command runs `scripts/validate_seed_pools.py` with no arguments and then asserts `cross_check >= 15` in the regenerated report. If the reference existed only inside the private scratch port, a plain harness run could never reproduce the cross_check block, making the blocking verify unreproducible.
- **Fix:** The scratch port (uncommitted, in the session scratchpad) emits a JSON of numeric reference VALUES + metadata; the harness reads it when present. No reference code crosses the repo boundary (wpwpwp never used; `find` check for `GTJA_Alpha191.py` / `101Alpha_code_*.py` is empty).
- **Files:** experiments/seed_pools/cross_check_reference.json. **Commit:** `d9b88a9`.

**2. [Rule 3 - Blocking/environment] Ran via the main-repo interpreter and panel (worktree lacks gitignored `.venv` + `data/panel` + `.env`)**
- **Found during:** Task 1 first run.
- **Issue:** The plan's verify commands use `.venv/bin/python` and the panel; both are gitignored and absent in the parallel worktree.
- **Fix:** Used the absolute main-repo interpreter with `ALPHA_PANEL_DIR=<main>/data/panel` and `PYTHONPATH=src` (same adaptation as 04-02/04-03). Deliverables land in the worktree unchanged.
- **Files modified:** none (run-environment only).

---

**Total deviations:** 2 (1 reproducibility artifact addition, 1 environment adaptation). No seed, generator, or frozen-contour file was modified; the Task-3 fix-loop was never triggered because zero transfer errors were found.

## Notes Recorded in the Report (orchestrator's independent findings)

1. alpha158 RANK{5,10,20,30,60}: weak-rank (helper.TS_RANK) vs qlib average-rank divergence occurs ONLY in tied-price windows (100% of diffs in ties, 0 outside) — accepted convention, helper.py frozen; verdicts stand.
2. alpha158 corr5/cord5/corr10: 6/4/1 isolated +/-inf cells from zero-variance correlations — counted (`n_inf`), folded into coverage as dead cells, far below any threshold.
3. alpha101: 19 stubs are inapplicable-missing-field (18 industry + 1 cap), enumerated by name.
4. alpha191: 5 benchmark-adapt formulas (#30/#75/#149/#181/#182) use IMOEX per the committed inventory.

## Issues Encountered

- pandas FutureWarning noise from alpha191 seeds using bare `c.pct_change()` (deprecated default `fill_method='pad'`). Cosmetic: values compute, all gates pass; changing the committed 04-04 return convention across the pool is out of this plan's minimal-change scope. The scratch reference reproduced the same semantics (`ffill().pct_change(fill_method=None)`), confirming values match under the current convention. Left for a future maintenance pass if pandas removes the default.

## Known Stubs

None introduced by this plan. The 19 alpha101 inapplicable stubs are inherited by design from 04-03 and are the subject of classification here (documented, listed by name, not errors).

## Next Phase Readiness

- Phase-04 blocking gate satisfied: the user's requirement ("В КОНЦЕ ПРОВЕРЬ ЧТО ВСЕ ФАКТОРЫ КОРРЕКТНО ПЕРЕНЕСЕНЫ И ВАЛИДНЫ НА ПИТОНЕ!") is met with a machine-verifiable report covering all 450 formulas.
- Re-run anytime: `PYTHONPATH=src .venv/bin/python scripts/validate_seed_pools.py` (exit 0 == clean); `PYTHONPATH=src .venv/bin/python -m pytest tests/test_seed_pools.py -q` for the fast gate.
- Seed-pool activation (copying subsets into `initial_programs/`) remains a deliberate future step; nothing auto-activates.

## Self-Check: PASSED

- Files verified present: `scripts/validate_seed_pools.py`, `tests/test_seed_pools.py`, `experiments/seed_pools/validation_report.json`, `experiments/seed_pools/validation_report.md`, `experiments/seed_pools/cross_check_reference.json`, this SUMMARY.
- Commits verified in log: `1cd5bc0`, `c260363`, `d9b88a9`.
- Final gate re-confirmed: totals {count:450, valid:417, high_nan:14, inapplicable:19, errors:0, leak_fail:0, dangerous_fail:0}; cross_check 27 records, 0 failures, all 15 low-confidence alpha191 rows present; wpwpwp absent; `git diff` empty over helper.py / initial_programs/ / gigaevo_core/ / seed_pools/{ops,manifest}.py; zero deletions in the plan's commits.

---
*Phase: 04-alpha158-alpha101-alpha191*
*Completed: 2026-07-17*
