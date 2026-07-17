---
phase: 04-alpha158-alpha101-alpha191
plan: 04
subsystem: seed-pools
tags: [alpha191, gtja, seed-pools, formula-inventory, benchmark-adapt, numpy, pandas, codegen]

# Dependency graph
requires:
  - phase: 04-01
    provides: seed_pools.ops (SMA_CN, WMA_CN, COUNT, SUMIF, HIGHDAY, LOWDAY, REGRESI, COVARIANCE, PRODUCT, GREATER, LESS, SLOPE_T, ...) + seed_pools.manifest.write_manifest
provides:
  - "experiments/seed_pools/alpha191_formula_inventory.md — grounded DSL translation of all 191 GTJA formulas (the single source of formula bodies)"
  - "src/seed_pools/alpha191/ — 191 entrypoint(panel) seeds rendered from the inventory + index.json manifest"
  - "scripts/gen_alpha191.py — inventory parser + renderer + --smoke gate"
affects: [04-05 (transfer-validation harness: low-confidence rows are the cross-check priority)]

# Tech tracking
tech-stack:
  added: []  # no new packages — numpy 2.5.0 / pandas 2.2.2 already pinned
  patterns:
    - "Grounded translation: the committed inventory .md is the ONLY source of formula bodies; the generator parses it and inserts each expression verbatim (no transcription from memory, no reference code)"
    - "Seeds render minimal per-formula imports (word-boundary operator detection) + a field-driven variable prelude (c/o/h/l/v/vw/val/ret/pc/bm) + return <inventory expression>"
    - "Docstrings sanitised against BOTH static guards (leakcheck.scan_source + gigaevo DANGEROUS_PATTERNS)"

key-files:
  created:
    - experiments/seed_pools/alpha191_formula_inventory.md
    - scripts/gen_alpha191.py
    - src/seed_pools/alpha191/__init__.py
    - src/seed_pools/alpha191/index.json
    - src/seed_pools/alpha191/seed_a191_001.py … seed_a191_191.py (191 files)
  modified: []

key-decisions:
  - "191 GTJA formulas translated into OUR DSL over predeclared c/o/h/l/v/vw/val/ret/pc/bm; SMA_CN/WMA_CN from the report recursion, NOT the reference ewma approximation (Pitfall 2)"
  - "amount → value (not turnover); benchmark → imoex per-date; benchmark-open absent → index up/down approximated as bm vs SHIFT(bm,1) (#75, #182)"
  - "5 benchmark-adapt (#30 FF-residual→market-model, #75, #149 down-market beta, #181 benchmark dispersion, #182), 186 computable, 0 inapplicable (GTJA-191 uses no industry/cap)"
  - "Small-window GTJA correlations/products (#32/#64/#73/#77/#113/#157/#179) use inline min_periods-safe rolling corr / identity collapse because ops floors min_periods at 5/2 — fixed in the inventory, NOT in the shared ops.py"

requirements-completed: [SEED-03]

# Metrics
duration: ~24min
completed: 2026-07-17
---

# Phase 4 Plan 04: GTJA Alpha191 Pool (grounded by a committed formula inventory) Summary

**191 GTJA Alpha191 formulas translated into our DSL in a committed, machine-parseable inventory, then rendered into 191 causal `entrypoint(panel)` seeds — benchmark-dependent formulas adapted to IMOEX, both static guards clean, and the reference code never vendored.**

## Performance

- **Duration:** ~24 min
- **Started:** 2026-07-17T03:06:31Z
- **Tasks:** 3
- **Files created:** 195 (1 inventory + 1 generator + 1 package init + 1 manifest + 191 seeds)

## Accomplishments

- **Task 1 — Wave-0 grounded inventory** (`experiments/seed_pools/alpha191_formula_inventory.md`): the GTJA reference (`wpwpwpwpwpwpwpwpwp/Alpha-101-GTJA-191`, 2240 lines, 191 defs) was read **online only** to translate the mathematics of each formula into our DSL. Every one of the 191 rows carries a one-line expression, its fields, a disposition class, a confidence, and provenance "translated from GTJA report formula N". 186 computable, 5 benchmark-adapt (#30/#75/#149/#181/#182), 0 industry/cap. `SMA(X,n,m)`/`WMA(X,n)` were translated from the report recursion, not the reference's removed `pd.ewma`.
- **Task 2 — renderer + batch #1-96** (`scripts/gen_alpha191.py`): parses the inventory table (`_load_inventory`), renders each row into a seed (`_render`) with word-boundary operator import detection, a field-driven prelude, and `return <expression>` inserted verbatim; `_sanitise_doc` neutralises both guards. Batch #1-96 verified: files present, each cites `GTJA #N`, whitespace-normalized expression matches its inventory row, `scan_source` clean, amount→value.
- **Task 3 — batch #97-191 + manifest + smoke**: full 191-file pool; `index.json` count==191 with `benchmark_adapt` (#30/#75/#149/#181/#182) and `inapplicable` ([]); `--smoke 15` runs a sample forced to include #182 (benchmark), SMA_CN, and ≥3 low-confidence formulas through `check_factor_code` (scan + prefix-replay) — **15/15 clean, exit 0**.
- Whole pool clean by **both** static gates (`leakcheck.scan_source` == [] and `DANGEROUS_PATTERNS` IGNORECASE == "dangerous-clean") on all 191 files.

## Task Commits

1. **Task 1: grounded inventory** — `e89622a` (feat) — 191-row translated inventory + `alpha191/__init__.py`
2. **Task 2: renderer + #1-96** — `e891d00` (feat) — `gen_alpha191.py` + `seed_a191_001..096.py`
3. **Task 3: #97-191 + manifest + smoke** — `ed0b224` (feat) — `seed_a191_097..191.py` + `index.json` + `--smoke` mode

## Files Created

- `experiments/seed_pools/alpha191_formula_inventory.md` — 191-formula grounded translation (245 lines)
- `scripts/gen_alpha191.py` — inventory-driven renderer + `--smoke` gate (251 lines)
- `src/seed_pools/alpha191/__init__.py` — package docstring
- `src/seed_pools/alpha191/seed_a191_001.py` … `seed_a191_191.py` — the 191 seeds
- `src/seed_pools/alpha191/index.json` — manifest {pool, count=191, files, benchmark_adapt, inapplicable}

## Decisions Made

- **Grounded, not from memory.** The inventory `.md` is the single source of formula bodies; the generator inserts each expression verbatim and asserts the file body contains it (whitespace-normalized) — this is the T-04-06 mitigation.
- **Field map.** amount→`value` (NOT the `turnover` ratio, Pitfall 8), prev_close→`c.shift(1)`, returns→`c.pct_change()`, benchmark→`imoex` per-date via `.groupby(level="begin").first()`.
- **Benchmark adaptation.** Beyond the plan's named #75/#182, three further market-dependent formulas (#30 Fama-French residual, #149 down-market conditional beta, #181 benchmark return-dispersion) were classified `benchmark-adapt` with documented IMOEX market-model approximations rather than left unfaithful or dropped.
- **Confidence for 04-05.** 143 high / 33 medium / 15 low. The 15 low-confidence rows (report-ambiguous windows, SELF-recursion #143, SUMAC #165/#183, skewness #166, DMI/ADX #172/#186, big conditional #55/#69/#137) are flagged as the cross-check priority for Plan 04-05.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Small-window GTJA correlations/products break the shared operators**
- **Found during:** Task 1 execution-verification (exec-check of all 191 against the real train panel).
- **Issue:** 7 formulas use GTJA `CORR` windows < 5 (#32=3, #64=4, #73=4, #77=3, #113=2, #179=4) or window-1 `PROD`/`SUM` (#157). `ops.TS_CORR`/`PRODUCT` floor `min_periods` at 5/2, so pandas raises `min_periods N must be <= window`.
- **Fix:** corrected in the **inventory** (the source of truth), NOT in `src/seed_pools/ops.py` (which the sibling alpha158/alpha101 plans also import and which is unit-tested by 04-01). Sub-5 correlations use an inline `x.rolling(n, min_periods=2).corr(y, pairwise=False)`; window-1 `PROD`/`SUM` are collapsed to their identity. Each edited row carries a provenance note explaining the substitution. All 191 then execute cleanly.
- **Files:** `experiments/seed_pools/alpha191_formula_inventory.md` (rows 32/64/73/77/113/157/179). **Commit:** `e89622a`.

**2. [Rule 2 - Correctness] Extra benchmark-dependent formulas adapted to IMOEX**
- **Issue:** the plan named only #75/#182 as benchmark-adapt, but #30 (FF 3-factor residual), #149 (down-benchmark conditional beta) and #181 (benchmark return-dispersion) also depend on the market index.
- **Fix:** classified all five as `benchmark-adapt` on `bm` (IMOEX) with documented market-model approximations (MOEX has no SMB/HML and no index-open); provenance notes record each approximation. Result: 186 computable / 5 benchmark-adapt / 0 inapplicable — within Assumption A1's expected range.
- **Files:** inventory rows 30/149/181. **Commit:** `e89622a`.

**3. [Rule 1 - Plan-command bug] Task 2 acceptance uses 2-digit filenames**
- **Issue:** Task 2's literal check `for n in $(seq -w 1 96)` pads to 2 digits (`seed_a191_01.py`), contradicting the mandated 3-digit zero-pad (`seed_a191_001.py`, confirmed by the objective and Task 3's `seq -w 1 191`).
- **Fix:** kept the correct 3-digit naming and verified `#1-96` with 3-digit padding (`printf %03d`). No code change; the plan command is the inconsistency.

No architectural changes (Rule 4) were needed; no authentication gates were encountered.

## Known Stubs

None. All 191 formulas render real factor expressions (0 inapplicable-missing-field rows; GTJA-191 uses no industry/cap fields). The generator retains an all-NaN stub path for inapplicable rows, but no inventory row triggers it.

**Coverage note (informational, for Plan 04-05, not a stub):** 10 sparse rank-correlation-over-short-window formulas (#36/#64/#74/#90/#105/#119/#130/#138/#141/#179) fall below `COVERAGE_MIN=0.5` on the MOEX universe and will likely earn a "high-NaN" verdict in the 04-05 transfer harness — expected per RESEARCH Pitfall 5 (correlation of ranks over few bars is NaN without local variance), not a translation error. They remain causal and pass both static gates.

## Self-Check: PASSED

- Files verified present: inventory .md, `gen_alpha191.py`, `alpha191/__init__.py`, `index.json`, 191 `seed_a191_*.py`.
- Commits verified in log: `e89622a` (inventory), `e891d00` (renderer+#1-96), `ed0b224` (#97-191+manifest+smoke).
- Gates: `scan_source` == [] on all 191; `DANGEROUS_PATTERNS` (IGNORECASE) == dangerous-clean; `--smoke 15` exit 0; every file matches its inventory expression (normalized) and cites `GTJA #N`.
- Invariants: no `GTJA_Alpha191.py` in the repo; `git diff` empty over `helper.py`, `initial_programs/`, `gigaevo_core/`, `seed_pools/ops.py`, `seed_pools/manifest.py`; STATE.md/ROADMAP.md and sibling alpha158/alpha101 files untouched.

---
*Phase: 04-alpha158-alpha101-alpha191*
*Completed: 2026-07-17*
