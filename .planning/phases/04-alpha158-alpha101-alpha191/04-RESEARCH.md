# Phase 4: Пулы сидов Alpha158 / Alpha101 / Alpha191 — Research

**Researched:** 2026-07-17
**Domain:** Formulaic-alpha factor libraries (qlib Alpha158, Kakushadze Alpha101, GTJA Alpha191) ported to the MOEX single-stock panel as `initial_programs`-contract seed factors + a transfer-validation harness.
**Confidence:** HIGH on panel schema / seed contract / machinery / Alpha101 & Alpha158 inventories; MEDIUM on the full per-formula Alpha191 field audit (reference summarised, not enumerated line-by-line — a Wave-0 audit task is recommended).

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **Formula sources (locked):**
  - Alpha158: feature definitions from `Alpha158DL.get_feature_config()` in `microsoft/qlib` `qlib/contrib/data/loader.py`.
  - Alpha101: Kakushadze, arXiv:1601.00991 (PDF https://arxiv.org/pdf/1601.00991).
  - Alpha191 (GTJA) + reference implementations of Alpha101 & Alpha191: `github.com/wpwpwpwpwpwpwpwpwp/Alpha-101-GTJA-191` (`GTJA_Alpha191.py`, `101Alpha_code_1.py`, `101Alpha_code_2.py`, both PDFs).
- **Mandatory final step (locked):** every formula of every pool executes on the real panel; a verdict per formula; **zero execution errors**; sample value cross-check against the reference implementations. User's literal words: *«В КОНЦЕ ПРОВЕРЬ ЧТО ВСЕ ФАКТОРЫ КОРРЕКТНО ПЕРЕНЕСЕНЫ И ВАЛИДНЫ НА ПИТОНЕ!»*.

### Claude's Discretion
- Module layout (`src/seed_pools/` or a subpackage of `src/alpha_factors/`), provided `src/gigaevo_core/gigaevo/` (frozen core-v1) is never edited.
- Reuse `src/alpha_factors/helper.py` operator library (RANK, ZSCORE, ALL-CAPS) or a separate pool-operator module.
- Adaptation policy: benchmark-dependent Alpha191 formulas → IMOEX; fields absent from the panel (amount, turnover, industry) → `inapplicable` policy with per-name recording; cross-check tolerances.
- Seed-generation format: a script that emits `entrypoint(panel) -> factor` files in the `initial_programs` contract, and the subset-selection mechanism.

### Deferred Ideas (OUT OF SCOPE)
- Wiring the new pools in as *active* seeds in a live experiment (separate decision: subset choice + run budget).
- Selecting a top IC-on-train subset for a reduced seed set (after transfer validation).
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| SEED-01 | Alpha158 pool: features from `Alpha158DL.get_feature_config()` over the MOEX OHLCV+vwap panel; each feature as an `entrypoint(panel) -> factor` seed | §Panel Schema (all fields present), §Pool Inventory: Alpha158 (158/158 computable, family templates + windows), §Operator Kit (8 new ops), §Generation Strategy |
| SEED-02 | Alpha101 pool: all 101 Kakushadze formulas with rank/decay_linear/ts_* per the paper; sample cross-check vs reference | §Pool Inventory: Alpha101 (exact operator glossary from the PDF; 82 computable, 18 industry, 1 cap), §Operator Kit (3 new ops), §Validation Harness (cross-check method) |
| SEED-03 | Alpha191 (GTJA) pool: all 191 formulas per `GTJA_Alpha191.py`; benchmark-dependent adapted to IMOEX; formulas inapplicable from missing fields documented by name | §Pool Inventory: Alpha191 (field map, benchmark→imoex, amount→value), §Operator Kit (SMA/WMA/COUNT/SUMIF/… new ops), §Pitfalls (Chinese conventions), §Open Questions (per-formula audit task) |
| SEED-04 | Unified pool interface: seed-file generation in `initial_programs` format, subset selection, no-future-leak (lags + rolling only); the existing 60 seeds and the evolution contour untouched | §Seed Contract, §Generation Strategy (pools live OUTSIDE `initial_programs/`; `DirectoryProgramLoader` globs `*.py`), §Leak Discipline |
| SEED-05 | Transfer-validation report: every formula executes on the real panel, verdict each (valid / high-NaN / inapplicable-missing-field), zero execution errors; sample values cross-checked vs reference | §Validation Harness Design (verdict classes, zero-exception rule, cross-check, report format/location) |
</phase_requirements>

## Summary

The MOEX panel already carries every field these three libraries need for the overwhelming majority of formulas: `open/high/low/close/adj_close/volume/vwap` plus `value` (= close×volume, the ruble **amount**, verified ratio 0.9998), `ret` (daily return), `imoex` (index level → the **benchmark** substitute for GTJA's CSI300) and `mkt_ret`. The only genuinely missing inputs are **industry classification** and **market cap / shares outstanding**, which affect a small, enumerable subset: Alpha101 has exactly **18 industry-neutralised formulas** `[48,58,59,63,67,69,70,76,79,80,82,87,89,90,91,93,97,100]` and **1 cap-dependent** `[56]`; Alpha158 needs **none** (pure OHLCV+vwap, 158/158 computable); Alpha191 (GTJA) uses no industry/cap at all — only ~1–3 benchmark-dependent formulas (e.g. #182) need adaptation to IMOEX, and the benchmark *open* is unavailable (approximate from `imoex`).

The seed contract is well established by the 60 existing seeds: a standalone `.py` file exposing `entrypoint(panel) -> wide (begin×secid) frame`, importing operators via `from helper import …`, reading fields via `panel["close"].unstack("secid")`. Candidate code runs sandboxed and is scanned by two guards (`gigaevo.programs.constants.DANGEROUS_PATTERNS` at evolution time and `factor_research.leakcheck` at Stage 2) that forbid future-reads, `os/sys/subprocess/open(` imports, self-loading data, `foundation` imports and hardcoded 2020+ date literals — all under `re.IGNORECASE`. The operator kit gap is small and mostly shared across pools: ~15 new operators (COVARIANCE, SIGNEDPOWER, PRODUCT, rolling-regression-on-time SLOPE/RSQUARE/RESI, QUANTILE, elementwise GREATER/LESS, IMAX/IMIN, and the GTJA-specific SMA/WMA/COUNT/SUMIF/HIGHDAY/LOWDAY/REGRESI). Everything else already exists in `helper.py`.

**Primary recommendation:** Generate the 450 seed files with a **parametric generator** (≈35 family templates, not 450 hand-written files) into a **separate package `src/seed_pools/`** (NOT `src/alpha_factors/initial_programs/`, which `DirectoryProgramLoader` globs wholesale — dropping files there would activate all 450 as live evolution seeds and violate SEED-04). Put the ~15 new operators in `src/seed_pools/ops.py` (importable at both evolution time — `src/` is on `sys.path` — and harness time via `PYTHONPATH=src`), reuse `helper.py` for the overlap, and leave `helper.py` byte-identical so the exp11/12 LLM vocabulary is unchanged. Build the transfer harness as a trusted offline script (`scripts/validate_seed_pools.py`) that runs each seed on the real `train` panel, classifies a verdict, runs the causal prefix-replay leakcheck, and cross-checks a sample against a **ported** (not vendored) reference — because the wpwpwp reference code uses removed pandas <0.18 APIs (`pd.ewma`, `pd.rolling_corr`) and is **unlicensed** (no LICENSE file → do not copy the code; reimplement the maths from the paper/report and cite).

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Formula → factor computation | Problem plugin (`src/seed_pools/`) | Operator library (`helper.py` reuse) | Domain-specific factor code lives beside `alpha_factors`, never in frozen `gigaevo_core` |
| Operator vocabulary (new ops) | `src/seed_pools/ops.py` | — | Kept out of `helper.py` so the evolution DSL shown to the LLM stays identical (SEED-04) |
| Seed-file generation | Offline script (`scripts/gen_seed_pools.py`) | family templates | Parametric emission, "no 450 hand-copies" (CONTEXT specifics) |
| Panel access / partitioning | `src/foundation/` (trusted, harness only) | — | Seeds never import foundation (leak guard); the harness may, as offline trusted code |
| Transfer validation + cross-check | Offline script (`scripts/validate_seed_pools.py`) | `factor_research.leakcheck` reuse | Runs outside the evolution loop, like `run_stage2.py` |
| Reference cross-check runtime | Scratch/uncommitted port | — | Unlicensed + pandas-<0.18 reference cannot be vendored or run as-is |

## Panel Schema Ground Truth

**Verified by reading `data/panel/train.parquet`** `[VERIFIED: pandas read_parquet, this session]`.

- **Index:** `MultiIndex(['begin' (datetime64), 'secid' (str)])`, 2 levels. Seeds `.unstack("secid")` → wide `(begin × secid)`; `validate._to_wide` accepts a wide frame or a `(begin,secid)` Series.
- **Universe grows over time:** train 32 secids / 1707 dates (2013-03-25→2019-12-30); val 44 / 1011 (2020→2023); test 50 / 613 (2024→2026-06). Cross-sectional rank is over the *live* names per bar (listing/delisting is real — see Pitfalls).
- **Columns (20):** `close, adj_close, ret, dividend, div_yield, shares_factor, imoex, mkt_ret, mcftrr, usdrub, ruonia, brent, open, high, low, volume(int), value, vwap, num_trades(int), turnover`.
- **Exposed to candidates** (`panel_loader._EXPOSED_COLUMNS`): the above minus the realised-return family; `mcftrr` (total-return benchmark) is held out for the champion report and NOT in the factor view.

### Source-field → panel-column mapping

| Library field | Panel column | Notes |
|---------------|--------------|-------|
| open / high / low / close | `open` / `high` / `low` / `close` | Present. OHLC is **NaN on non-trading bars** (volume=0), while `close` is carried — NaN policy matters. |
| price for momentum | `adj_close` | Split/adjustment-clean; existing momentum seeds use it. |
| volume (shares) | `volume` | int64. |
| **amount / dollar-volume** (Alpha191 AMOUNT; Alpha101 `adv{d}`) | **`value`** | **Verified `value ≈ close×volume`, median ratio 0.9998** → this is the ruble traded amount. `adv{d}` = `TS_MEAN(value, d)`. |
| vwap | `vwap` | Present, 0.7% NaN, all >0 where present. |
| returns (close-to-close) | `ret` (total return) or `close.pct_change()` | `ret` is total return incl. dividends; use `close.pct_change()` for strict price-return fidelity (minor — discretion). |
| **benchmark index close** (GTJA CSI300) | **`imoex`** | Index *level*; also `mkt_ret` = index return. |
| benchmark index **open** | **MISSING** | No index open — approximate `imoex.shift(1)` or use `sign(imoex.diff())` (affects ~1 GTJA formula, e.g. #182). |
| prev_close (GTJA) | `close.shift(1)` | Derive. |
| industry / sector (IndClass) | **MISSING** | Alpha101 only (18 formulas). |
| market cap (`cap`), shares outstanding | **MISSING** | `shares_factor` is a split factor, not shares outstanding. Alpha101 #56 only. |

> Note the naming trap: GTJA's reference calls the dollar-amount field `turnover`, but **our panel's `turnover` is a share-turnover *ratio*** (median 0.0006, max 0.10) — NOT the amount. The amount is `value`. Do not map GTJA amount → our `turnover`.

## Standard Stack

No new external packages. Everything is `numpy 2.5.0 / pandas 2.2.2 / scipy 1.18.0`, already pinned in `requirements.lock.txt` `[VERIFIED: .venv import check, this session]`.

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| pandas | 2.2.2 | wide-frame rolling ops, unstack/rank | The entire factor layer is pandas; seeds already use it |
| numpy | 2.5.0 | elementwise maths, `np.minimum/maximum`, regression | Underpins operators |
| scipy | 1.18.0 | (optional) `linregress` for regression ops; hand-rolled is fine | Already a dependency |

### Supporting (reuse, do not reinstall)
| Module | Purpose | When to Use |
|--------|---------|-------------|
| `src/alpha_factors/helper.py` | RANK, DELTA, SHIFT, TS_CORR, TS_MIN/MAX, TS_ARGMAX/MIN, TS_RANK, TS_SUM, TS_STD, DECAYLINEAR, SCALE, SIGN, LOG, REGBETA, EMA | Reuse by import for every operator that already exists |
| `src/factor_research/leakcheck.py` | `check_factor_code` = static scan + prefix-replay | Reuse in the harness to prove each seed is causal & guard-clean |
| `src/foundation/panel_loader.py` | `load_panel("train", include_warmup=True)` | Harness only (trusted); seeds must NOT import it |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Reimplement Alpha158 expressions | Install `qlib` and call its expression engine | qlib is **not installed** and pulls a heavy stack; the loader expressions are simple to port; verified qlib import fails — avoid the dependency |
| New ops in `src/seed_pools/ops.py` | Extend `helper.py` (precedent: TS_SKEW/TS_CORR were added there for a prior pool) | Extending `helper.py` changes the LLM DSL vocabulary → breaks exp11/12 comparability (SEED-04). Separate module keeps the contour untouched |
| 450 hand-written files | Parametric generator (~35 templates) | Generator satisfies both SEED-01 ("each feature a seed file") and CONTEXT ("parametrize families, no copy-paste") |

## Package Legitimacy Audit

**No external packages are installed in this phase.** All operators are built on the already-pinned `numpy/pandas/scipy`. slopcheck / registry verification is **not applicable** — there is nothing to install. The wpwpwp reference repo is explicitly **not** added as a dependency (see Licensing).

## Architecture Patterns

### System Architecture Diagram

```text
 SOURCES (locked)                       GENERATION (offline, one-time)
 ┌───────────────────────┐             ┌──────────────────────────────────────┐
 │ qlib loader.py        │──Alpha158──▶│ scripts/gen_seed_pools.py            │
 │ Kakushadze PDF (101)  │──Alpha101──▶│  family templates × params/windows   │
 │ GTJA report / ref py  │──Alpha191──▶│  → emits *.py entrypoint(panel) files│
 └───────────────────────┘             └───────────────┬──────────────────────┘
                                                        │ writes (NOT into initial_programs/)
                                                        ▼
                                   src/seed_pools/{alpha158,alpha101,alpha191}/*.py
                                   src/seed_pools/ops.py   (new operators)
                                                        │
                          ┌─────────────────────────────┼──────────────────────────────┐
                          ▼ (harness, trusted offline)   │ (deferred: subset activation)
        ┌───────────────────────────────────────┐       ▼
        │ scripts/validate_seed_pools.py         │   copy chosen files → 
        │  load_panel("train", warmup)           │   src/alpha_factors/initial_programs/
        │  for each seed:                        │   (DirectoryProgramLoader globs *.py)
        │   1. exec → entrypoint(panel) → F      │
        │   2. verdict: valid / high-NaN /       │        ┌──────────────────────────┐
        │      inapplicable-missing-field        │        │ evolution loop (untouched)│
        │   3. leakcheck.check_factor_code(F)    │        └──────────────────────────┘
        │   4. sample cross-check vs ported ref  │
        └───────────────┬───────────────────────┘
                        ▼
        experiments/seed_pools/validation_report.{json,md}   (SEED-05 deliverable)
```

### Recommended Project Structure
```text
src/seed_pools/
├── __init__.py            # one-line package docstring (namespace on src/ path)
├── ops.py                 # NEW operators (COVARIANCE, SIGNEDPOWER, PRODUCT, SLOPE_T,
│                          #   RSQUARE_T, RESI_T, QUANTILE, GREATER, LESS, IMAX, IMIN,
│                          #   SMA_CN, WMA_CN, COUNT, SUMIF, HIGHDAY, LOWDAY, REGRESI)
├── families.py            # parametric family builders shared by the generator
├── alpha158/seed_a158_*.py   # generated (158 files)
├── alpha101/seed_a101_*.py   # generated (101 files; 19 are documented-inapplicable stubs)
└── alpha191/seed_a191_*.py   # generated (191 files)
scripts/
├── gen_seed_pools.py      # emits the *.py seed files from families.py
└── validate_seed_pools.py # SEED-05 transfer-validation harness
tests/
├── test_pool_operators.py # unit tests for ops.py (mirror tests/test_new_operators.py)
└── test_seed_pools.py     # smoke: a sample of generated seeds run & pass leakcheck
```

### Pattern 1: Seed contract (verified from existing seeds)
**What:** a standalone module with one public `entrypoint(panel) -> wide frame`.
**Example** (`// Source: src/alpha_factors/initial_programs/seed_49_close_vs_vwap.py`, verified this session):
```python
from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN            # + `from seed_pools.ops import ...` for new ops

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c  = panel["close"].unstack("secid")    # (begin × secid) wide
    vw = panel["vwap"].unstack("secid")
    press = c / vw.where(vw > 0) - 1.0
    return RANK(TS_MEAN(press, 10))          # return wide frame; harness owns time-stepping
```
- Return a **wide `(begin × secid)`** frame (or a `(begin,secid)` Series). `validate._to_wide` normalises.
- Allowed imports at execution time: `helper`, `seed_pools.ops`, `pandas`, `numpy`. `sys.path` contains **`src/alpha_factors`** and **`src/`** (`default_pipelines.py:199` → `python_path=[problem_dir, problem_dir.parent]`), so `from seed_pools.ops import …` resolves. `[VERIFIED: default_pipelines.py, execution.py, this session]`

### Pattern 2: Parametric family (Alpha158 rolling group)
**What:** one template emits a family across windows `[5,10,20,30,60]`.
```python
# family "STD": qlib  Std($close, d)/$close
def make_std(d):
    def entrypoint(panel):
        c = panel["close"].unstack("secid")
        return TS_STD(c, d) / c
    return entrypoint
# generator writes 5 files STD5/10/20/30/60 with a sanitised docstring
```

### Anti-Patterns to Avoid
- **Dropping generated files into `src/alpha_factors/initial_programs/`.** `DirectoryProgramLoader.load` globs `initial_programs/*.py` and adds *every* file as a live seed — 450 files would silently join the evolution archive and break SEED-04. Keep pools in `src/seed_pools/`; "subset selection" = copy chosen files into `initial_programs/` in the deferred activation phase.
- **Editing `helper.py`.** Changes the operator vocabulary the mutation LLM sees → breaks exp11/12 comparability.
- **Docstrings that trip the IGNORECASE guard.** `\bopen\s*\(`, `\binput\s*\(`, `\bfile\s*\(`, `\beval\s*\(`, `\bexec\s*\(`, `pathlib`, `foundation`, and `"20[2-3]\d-\d\d-\d\d"` date literals match inside comments too. e.g. a docstring "the open (auction) price" is rejected. The generator must sanitise emitted prose.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Cross-sectional rank / z-score / scale | custom `argsort` | `helper.RANK / ZSCORE / SCALE` | NaN-safe, per-bar, already vocabulary |
| Trailing rolling mean/std/sum/min/max/corr/argmax | new rolling code | `helper.TS_*`, `TS_CORR`, `TS_ARGMAX/MIN` | Verified causal & NaN-safe |
| Linear decay weighting | manual weights | `helper.DECAYLINEAR` | Same weights as WQ/GTJA decay_linear |
| Look-ahead / partition-escape detection | new scanner | `factor_research.leakcheck.check_factor_code` | Static scan + prefix-replay already exist; harness reuses them |
| Panel load with warmup + test lock | re-read parquet | `foundation.panel_loader.load_panel` (harness only) | Enforces the ALPHA_PARTITION test lock |
| Reference cross-check runtime | vendoring wpwpwp code | port the specific formula to pandas-2 in a scratch dir | wpwpwp code uses removed `pd.ewma/rolling_corr` and is unlicensed |

**Key insight:** the factor DSL is deliberately small and audited; new work is ~15 operators + a generator + a harness, not a new framework.

## Operator Kit Gap

Operators **already in `helper.py`** (reuse by import): RANK, ZSCORE, SCALE, TS_MEAN, TS_STD, TS_SKEW, TS_MAX, TS_MIN, TS_SUM, TS_RANK, TS_ARGMAX, TS_ARGMIN, EMA, DELTA, SHIFT(=delay), DECAYLINEAR, REGBETA, CORR, TS_CORR(=correlation), SIGN, LOG.

New operators to add in `src/seed_pools/ops.py` (all trailing/causal, NaN-safe):

| New op | Signature | Definition | Needed by | Source |
|--------|-----------|-----------|-----------|--------|
| COVARIANCE | `(x, y, d)` | rolling `cov(x,y)` over d bars | 101 (#), 191 (α99) | `[CITED: Kakushadze glossary]` covariance(x,y,d)=time-serial covariance |
| SIGNEDPOWER | `(x, a)` | `sign(x)·|x|^a` (paper literal: `x^a` — see Assumptions) | 101 | `[CITED: Kakushadze glossary]` |
| PRODUCT | `(x, d)` | rolling product over d bars | 101, 191 | `[CITED: Kakushadze glossary]` product=time-series product |
| SLOPE_T | `(x, d)` | slope of `x` regressed on time idx `[1..d]` | 158 (BETA) | `[VERIFIED: Context7 /microsoft/qlib]` Slope = slope between idx and feature |
| RSQUARE_T | `(x, d)` | R² of that regression | 158 (RSQR) | `[VERIFIED: Context7 /microsoft/qlib]` Rsquare |
| RESI_T | `(x, d)` | residual of that regression | 158 (RESI) | `[VERIFIED: Context7 /microsoft/qlib]` Resi |
| QUANTILE | `(x, d, q)` | rolling q-quantile | 158 (QTLU 0.8 / QTLD 0.2) | `[CITED: qlib loader.py]` Quantile |
| GREATER / LESS | `(x, y)` | elementwise `np.maximum/minimum` (scalar y ok) | 158 (KUP/KLOW, SUMP/N), 191 (MAX/MIN) | `[CITED: qlib loader.py]` Greater/Less |
| IMAX / IMIN | `(x, d)` | qlib index-of-max/min in window (mind convention vs `TS_ARGMAX`) | 158 (IMAX/IMIN/IMXD) | `[VERIFIED: Context7 /microsoft/qlib]` IdxMax/IdxMin |
| SMA_CN | `(x, n, m)` | **recursive** `Y_t=(m·x_t+(n−m)·Y_{t−1})/n` | 191 (many) | `[ASSUMED]` GTJA def; NOT the `ewma(span=2n−1)` the reference uses |
| WMA_CN | `(x, n)` | GTJA weights `0.9^i` normalised | 191 | `[ASSUMED]` GTJA def |
| COUNT | `(cond, d)` | rolling count of True | 191 | `[CITED: reference GTJA_Alpha191.py]` |
| SUMIF | `(x, cond, d)` | rolling sum of `x` where cond | 191 | `[CITED: reference]` |
| HIGHDAY / LOWDAY | `(x, d)` | GTJA bars-since-extreme (≈ TS_ARGMAX/MIN, confirm convention) | 191 | `[CITED: reference]` |
| REGRESI | `(y, x, d)` | rolling residual of y on x | 191 | `[CITED: reference]` |

`min(x,d)`/`max(x,d)` in **Alpha101 are time-series** (`=ts_min/ts_max`) per the glossary — do NOT implement as elementwise. Elementwise pair-min/max is only `GREATER/LESS` (158/191).

## Seed Contract Spec (SEED-04)

- **Signature:** `entrypoint(panel: pd.DataFrame) -> pd.DataFrame` returning a wide `(begin × secid)` frame; harness owns time-stepping, so operators only describe the transform.
- **Data access:** `panel["<col>"].unstack("secid")`; market series that are one-per-date via `panel["mkt_ret"].groupby(level="begin").first()` (see seed_4).
- **Allowed imports:** `helper`, `seed_pools.ops`, `pandas`, `numpy`, `from __future__ import annotations`. Nothing else.
- **Forbidden (both `gigaevo.programs.constants.DANGEROUS_PATTERNS` and `factor_research.leakcheck.LOOKAHEAD_PATTERNS`, `re.IGNORECASE`)** `[VERIFIED: constants.py, leakcheck.py, this session]`:
  - `import os|sys|subprocess|shutil|glob|socket|urllib|requests|pickle`, `importlib`, `__import__(`, `eval(`, `exec(`, `open(`, `file(`, `input(`.
  - Future reads: `.shift(-`, `.diff(-`, `pct_change(-`, `SHIFT(x,-…)`, `DELTA(x,-…)`, `.bfill(`, `backfill`, `.interpolate(`, `center=True`, `[::-1]`, `sort_index(ascending=False)`.
  - Partition escape: `read_parquet|read_csv|read_pickle|read_hdf`, `load_panel`, `panel_loader`, `from/import foundation`, `foundation.`, `from/import splits`, `pathlib`.
  - Boundary conditioning: any `"20[2-3]\d-\d\d-\d\d"` literal or `Timestamp("20[2-3]…")`.
- **Causality (prefix-replay):** `factor_research.leakcheck.prefix_consistency` re-runs `entrypoint` on a truncated prefix and requires the overlapping tail to match. All proposed operators are trailing/causal (incl. `SMA_CN`'s recursion — `Y_t` depends only on the past), so pool seeds pass. Cross-sectional `RANK` is per-bar (no time leak).
- **Post-entrypoint (`validate.py`):** the factor is scored by the ТЗ walk-forward (Calmar default) with a `COVERAGE_MIN=0.5` gate — a factor covering <50% of live names per bar is invalid. Relevant to the harness "high-NaN" verdict threshold.

## Pool Inventories

### Alpha158 (SEED-01) — 158/158 computable, 0 inapplicable

`[CITED: raw qlib loader.py Alpha158DL.get_feature_config]` + `[VERIFIED: Context7 /microsoft/qlib operator semantics]`.

| Family | Count | Expression pattern | Fields | Status |
|--------|-------|--------------------|--------|--------|
| KBAR | 9 | KMID `(close-open)/open`, KLEN, KMID2, KUP, KUP2, KLOW, KLOW2, KSFT `(2·close-high-low)/open`, KSFT2 | OHLC | computable |
| price | 4 | `$field/$close` for OPEN0, HIGH0, LOW0, VWAP0 | OHLC+vwap | computable |
| rolling | 145 | 29 operators × windows [5,10,20,30,60] | OHLCV+vwap | computable |

The 29 rolling operators (each ÷close or ÷volume-normalised as in the loader): **ROC, MA, STD, BETA(=SLOPE_T), RSQR(=RSQUARE_T), RESI(=RESI_T), MAX, MIN, QTLU(q0.8), QTLD(q0.2), RANK(=TS_RANK), RSV, IMAX, IMIN, IMXD, CORR(close,log(volume+1)), CORD, CNTP, CNTN, CNTD, SUMP, SUMN, SUMD, VMA, VSTD, WVMA, VSUMP, VSUMN, VSUMD**. 9+4+145 = **158**. **No amount/industry/cap/benchmark needed** (loader fetch + my check). New ops required: SLOPE_T, RSQUARE_T, RESI_T, QUANTILE, GREATER, LESS, IMAX, IMIN.

### Alpha101 (SEED-02) — 82 computable / 18 industry / 1 cap

`[CITED: arXiv:1601.00991 PDF, extracted & parsed this session]`. Operator glossary confirmed verbatim (rank=cross-sectional; delay; correlation/covariance=time-serial; scale sum|x|=a; delta; signedpower=x^a; decay_linear; ts_min/max/argmax/argmin/rank; sum; product; stddev; returns=close-to-close; vwap; cap=market cap; adv{d}=avg daily **dollar** volume).

| Class | Count | Formulas | Disposition |
|-------|-------|----------|-------------|
| Computable on OHLCV+vwap+adv | 82 | all except below | generate as seeds |
| **Industry-neutralised** (IndClass) | **18** | **48, 58, 59, 63, 67, 69, 70, 76, 79, 80, 82, 87, 89, 90, 91, 93, 97, 100** | `inapplicable-missing-field` (no industry). Optional adaptation: replace `IndNeutralize(x,IndClass)` with cross-sectional demean (market-neutralise) — document if chosen |
| **Cap-dependent** | **1** | **56** (`… rank(returns * cap)`) | `inapplicable-missing-field` (no cap). Optional: drop the cap term or use `log(value)` size proxy |

- **`adv{d}` is NOT a blocker:** 45 formulas use adv → `TS_MEAN(value, d)` (value = dollar volume). Verified list: `[7,17,21,25,28,31,36,39,43,47,61,62,63,64,65,67,68,69,70,71,72,74,75,76,77,78,79,80,81,85,86,87,88,89,90,91,92,93,94,95,96,97,98,99,100]`.
- 44 formulas use vwap → present.
- New ops required: **COVARIANCE, SIGNEDPOWER, PRODUCT** (everything else is in `helper.py`).
- Existing overlap: seeds 23/24/38/60 already port Alpha#101/#6/#12 (smoothed) — the pool versions are the *raw* paper formulas; keep both (pool lives in `src/seed_pools/`, existing seeds untouched).

### Alpha191 / GTJA (SEED-03) — ~188–190 computable / ~1–3 benchmark-adapt / 0 industry-or-cap

`[CITED: reference GTJA_Alpha191.py summary]` + `[ASSUMED]` full per-formula audit (not enumerated line-by-line — **recommend a Wave-0 audit task**, see Open Questions).

- **Fields used:** open, high, low, close, vwap(avg_price), volume, **amount→`value`**, prev_close→`close.shift(1)`, returns→`ret`, **benchmark close→`imoex`**, benchmark open→**MISSING**.
- **Benchmark-dependent (adapt to IMOEX):** ~1–3 formulas (reference flags #75, #182). #182 needs benchmark *open* → approximate "index up-day" as `imoex > imoex.shift(1)`; document the adaptation per SEED-03.
- **Industry / cap:** GTJA-191 uses **neither** → no inapplicable-from-industry formulas (unlike Alpha101).
- New ops required: **SMA_CN, WMA_CN, COUNT, SUMIF, HIGHDAY, LOWDAY, REGRESI** (+ shared COVARIANCE, PRODUCT, GREATER/LESS, REGBETA reuse).
- **Do not port the reference literally:** it targets pandas <0.18 (`pd.ewma`, `pd.rolling_corr`, `pd.rolling_cov` — all removed, verified absent in 2.2.2) and computes only the *last row* per call (`iloc[-n:].rank(axis=0)`), not a full time-series. Reimplement each formula as full-panel wide-frame maths.

## Generation Strategy (recommended)

1. **`src/seed_pools/families.py`** — parametric builders: one function per family returning a closure `entrypoint`. ~9 (Alpha158 KBAR) + ~29 (Alpha158 rolling, param d) + per-formula closures for 101/191 (these are bespoke, not window-parametric, but share the ops kit). Total author surface ≈ 35 templates + 101 + 191 bespoke bodies (bodies are short, one expression each).
2. **`scripts/gen_seed_pools.py`** — iterates families/params/windows, renders each into a seed `.py` with: `from __future__ import annotations`, imports, a **sanitised** one-line docstring (no guard-tripping substrings), and the `entrypoint`. Writes to `src/seed_pools/{pool}/`. Deterministic filenames: `seed_a158_std20.py`, `seed_a101_006.py`, `seed_a191_042.py`.
3. **Inapplicable formulas are still emitted** as documented stubs (module docstring states the missing field + formula number) that the harness records as `inapplicable-missing-field` — this keeps the "one file per formula" completeness and the by-name documentation SEED-03/SEED-05 require, without counting as execution errors.
4. **Subset selection (SEED-04, minimal):** a manifest (`src/seed_pools/manifest.json`) listing files per pool + a helper `select(pool, subset) -> list[path]`; activation (deferred) copies selected files into `initial_programs/`. Because files import `from helper import …` / `from seed_pools.ops import …` and both resolve on the evolution `sys.path`, activation-by-copy needs no edits.

## Validation Harness Design (SEED-05)

**Script:** `scripts/validate_seed_pools.py` (trusted offline, mirrors `run_stage2.py`; run `PYTHONPATH=src .venv/bin/python scripts/validate_seed_pools.py`).

1. **Load real panel:** `load_panel("train", include_warmup=True)` (default `ALPHA_PARTITION=train_val`; TEST stays locked — never load test). Mirrors what seeds see during evolution (`context.FITNESS_PARTITION=train`).
2. **Per seed** (exec the file text in a namespace with `sys.path` = `[src, src/alpha_factors]`; get `entrypoint`):
   - Run `entrypoint(panel)` → wide `F`.
   - **Verdict:**
     - `valid` — ran; `F` is wide `(begin×secid)`, finite, and coverage ≥ `COVERAGE_MIN` (0.5) with NaN fraction below threshold.
     - `high-NaN` — ran, but live-cell NaN fraction above threshold (recommend a threshold, e.g. >50% of live cells NaN, or coverage <0.5); report the number, do not fail.
     - `inapplicable-missing-field` — the stub declares a missing field (industry/cap/benchmark-open); recorded by formula number with the reason. **Not** an execution error.
   - **Causality:** run `factor_research.leakcheck.check_factor_code(code, panel)` — static scan clean AND prefix-replay `ok`. Any lookahead/guard hit fails the seed loudly.
3. **Zero-exception rule (locked):** every *applicable* formula must run without raising. The 18 industry + 1 cap Alpha101 stubs and any benchmark-open GTJA stub are `inapplicable`, not errors, so the "zero errors" bar is on the ~432 applicable formulas.
4. **Reference cross-check (sample):** pick ~5–10 per pool (favour non-SMA formulas for exactness). Reimplement each in a scratch, **uncommitted** pandas-2 shim from the paper/report maths (NOT the wpwpwp code), run on the same OHLCV frame, compare. Tolerances: `rtol≈1e-3` for exact ops; looser / skip for SMA_CN-based (the reference's `ewma(span=2n−1)` differs from the true recursion). Record max abs diff per checked formula.
5. **Report (deliverable):** `experiments/seed_pools/validation_report.json` (machine) + `.md` (human) with per-pool counts (valid / high-NaN / inapplicable), the **named** inapplicable list, coverage & NaN stats, leakcheck pass/fail, and cross-check diffs. (Location mirrors the `experiments/exp_N/…report.{json,md}` convention; the planner may relocate to `docs/` if preferred.)
6. **Tests:** `tests/test_pool_operators.py` (unit-test each new op like `tests/test_new_operators.py` — random wide frames, sign/value assertions) and `tests/test_seed_pools.py` (smoke: a sample of generated seeds import, run, and pass leakcheck). Run: `PYTHONPATH=src .venv/bin/python -m pytest tests/`.

## Licensing / Compliance

| Source | License | Can we…? |
|--------|---------|----------|
| microsoft/qlib `loader.py` | **MIT** | Yes — reference/port Alpha158 expressions freely; attribute. `[ASSUMED: qlib repo is MIT — confirm LICENSE at port time]` |
| Kakushadze arXiv:1601.00991 | arXiv **non-exclusive distribution license**; formulas published as "explicit formulas that are also computer code" | Reimplement the formulas (maths/algorithms are not copyrightable) with citation. `[CITED: arXiv abstract]` |
| GTJA-191 formulas | Originate from a Guotai Junan Securities research report (the Chinese PDF in the repo) | Reimplement the formulas from the report maths with citation. |
| **wpwpwp/Alpha-101-GTJA-191 code** | **NO LICENSE file, no copyright notice** → all-rights-reserved by default | **Do NOT copy/vendor the `.py` code.** Use only as a private reference for value spot-checks; reimplement independently. `[VERIFIED: repo listing, no LICENSE, this session]` |

**Bottom line:** formulas-as-maths are safe to reimplement and cite; the reference *code* must not be committed. This also aligns with the pandas-2 incompatibility — we can't run it as-is anyway.

## Common Pitfalls

### Pitfall 1: Reference code cannot run (pandas <0.18 APIs)
**What goes wrong:** `pd.ewma`, `pd.rolling_corr`, `pd.rolling_cov` don't exist in pandas 2.2.2 (verified). A plan that "run the reference and diff" fails at import.
**How to avoid:** reimplement from maths; cross-check via a small scratch port (uncommitted), or hand-computed values.

### Pitfall 2: GTJA `SMA(X,n,m)` is a recursion, not an EMA
**What goes wrong:** the reference approximates SMA as `ewma(span=2n−1)`, correct only for `m=1`. Copying that gives wrong values for `m≠1` formulas.
**How to avoid:** implement the true recursion `Y_t=(m·X_t+(n−m)·Y_{t−1})/n`; expect the reference cross-check to *disagree* on SMA-based formulas (widen tolerance or exclude them).

### Pitfall 3: `DirectoryProgramLoader` globs `initial_programs/*.py`
**What goes wrong:** files placed in `initial_programs/` auto-activate as evolution seeds → SEED-04 violation.
**How to avoid:** pools live in `src/seed_pools/`; activation is a deliberate copy (deferred phase).

### Pitfall 4: Guard patterns match docstring prose (IGNORECASE)
**What goes wrong:** `open (`, `file (`, `input (`, `Path (`, `foundation`, `pathlib`, or a `2020-…` date literal in a comment silently rejects the seed.
**How to avoid:** generator sanitises emitted docstrings; a test asserts every generated file passes `scan_source` with zero findings.

### Pitfall 5: OHLC NaN on non-trading bars
**What goes wrong:** illiquid names have `volume=0` and `open/high/low/vwap=NaN` while `close` is carried; `(high-low)` denominators and rolling corrs produce NaN/inf spikes.
**How to avoid:** follow the existing seed idiom — `+1e-3/1e-12` epsilons, `.where(x>0)`, and rely on `min_periods` in the ops; verdict "high-NaN" catches over-sparse families.

### Pitfall 6: Growing universe & cross-sectional rank
**What goes wrong:** 32→44→50 names across partitions; a cross-sectional `RANK` mixes different universe sizes across time. Fine for factors (per-bar), but reference "last-row" cross-checks must align the same as-of universe.
**How to avoid:** cross-check on a fixed as-of date with the live names of that date.

### Pitfall 7: `ts_argmax` / IdxMax convention mismatch
**What goes wrong:** qlib `IdxMax` (index within window) vs `helper.TS_ARGMAX` (bars *since* max) differ; GTJA `HIGHDAY` differs again.
**How to avoid:** implement IMAX/IMIN/HIGHDAY/LOWDAY to the *source's* convention, not by reusing TS_ARGMAX blindly; unit-test against a hand example.

### Pitfall 8: `value` vs `turnover` naming
**What goes wrong:** mapping GTJA "turnover/amount" to our `turnover` (a ratio) instead of `value` (rubles) corrupts every amount-based formula.
**How to avoid:** amount = `value` (verified close×volume); `turnover` is a separate share-turnover ratio.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | everything | ✓ | 3.12.13 (uv) | — |
| pandas | ops, seeds, harness | ✓ | 2.2.2 | — |
| numpy | ops | ✓ | 2.5.0 | — |
| scipy | optional regression ops | ✓ | 1.18.0 | hand-rolled OLS |
| `data/panel/{train,val,test}.parquet` | harness | ✓ | built 2026-07-09 | — |
| qlib runtime | (none — we port expressions) | ✗ | — | reimplement Alpha158 exprs (no qlib needed) |
| wpwpwp reference code | cross-check | ✗ (unrunnable, unlicensed) | — | scratch pandas-2 port / hand-computed values |

**Missing with no blocker:** qlib runtime (not needed), the reference code (fallback = port). No blocking gaps.

## Security Domain

This phase emits **static formula code** that runs only inside the existing subprocess sandbox (`PythonCodeExecutor` with `RLIMIT_AS`, timeout, output caps) and is gated by the existing static scans. No auth/session/network/crypto surface is introduced.

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | — |
| V3 Session | no | — |
| V4 Access Control | no | — |
| V5 Input Validation | yes | Generated code must pass `DANGEROUS_PATTERNS` + `leakcheck.scan_source` (no `os/sys/subprocess/open(`, no future-reads, no partition escape) — enforced by a generator test |
| V6 Cryptography | no | — |
| V12 Files/Resources | yes (indirect) | Seeds perform no file I/O; harness reads only `data/panel/*` via `load_panel`; TEST parquet stays locked behind `ALPHA_PARTITION` |

| Threat pattern | STRIDE | Mitigation |
|----------------|--------|-----------|
| Generated seed reads future bars (lookahead "leak") | Tampering | prefix-replay + static scan in the harness; all ops trailing/causal |
| Seed self-loads gate/holdout data | Information disclosure | `read_parquet/load_panel/foundation` banned by guard; harness verifies |
| Vendoring unlicensed reference code | (compliance) | reimplement from maths; do not commit reference `.py` |

## State of the Art

| Old approach | Current approach | Impact |
|--------------|------------------|--------|
| `pd.ewma` / `pd.rolling_corr` / `pd.rolling_cov` (reference repo) | `.ewm().mean()` / `.rolling().corr()` / `.rolling().cov()` (pandas ≥0.18, we run 2.2.2) | Reference code must be reimplemented, not run |
| Hand-copy 158/101/191 formulas | Parametric family generator emitting the contract files | Meets "each feature a seed" + "no copy-paste" |

## Assumptions Log

| # | Claim | Section | Risk if wrong |
|---|-------|---------|---------------|
| A1 | Alpha191 uses no industry/cap and only ~1–3 benchmark formulas; ~188–190 computable | Pool Inventory: Alpha191 | If some formula needs an absent field, its verdict flips to inapplicable — **mitigated by the SEED-05 harness** which classifies every formula empirically. Add a Wave-0 per-formula field audit. |
| A2 | `signedpower(x,a)` implemented as `sign(x)·|x|^a` | Operator Kit | Paper writes literally `x^a`; wrong sign convention flips a few 101 factors. Confirm against reference values for a signedpower formula. |
| A3 | GTJA `SMA/WMA/HIGHDAY/LOWDAY` definitions per the report (not the reference's ewma approximation) | Operator Kit / Pitfall 2 | Cross-check will disagree on SMA formulas regardless; unit-test each op on a hand example. |
| A4 | qlib repo is MIT-licensed | Licensing | Low; confirm the LICENSE file when porting Alpha158. |
| A5 | qlib `IdxMax`/`ts_argmax` conventions as described | Operator Kit / Pitfall 7 | Off-by-window-index in IMAX/IMIN/IMXD; unit-test. |

## Open Questions (RESOLVED)

1. **Full Alpha191 per-formula field audit.** I have the reference's high-level field set + benchmark flags (#75, #182) but did not enumerate all 191 bodies. *Recommendation:* Wave-0 task in the plan — parse `GTJA_Alpha191.py` locally and classify each of 191 as computable / benchmark-adapt / inapplicable; the SEED-05 harness then confirms empirically. **RESOLVED: принято, 04-04 Task 1 (Wave-0 аудит + формульный inventory experiments/seed_pools/alpha191_formula_inventory.md).**
2. **Industry adaptation policy for the 18 Alpha101 formulas.** Strict `inapplicable` (CONTEXT default) vs a market-demean proxy for `IndNeutralize`. *Recommendation:* generate as documented `inapplicable` stubs by default; offer the demean-adapted variant as an optional second file if the user wants coverage. Confirm with user. **RESOLVED: дефолт принят (документированные заглушки, 04-03 Task 3); demean-вариант остаётся опцией на будущее по запросу пользователя.**
3. **Cross-check depth & tolerance.** How many formulas per pool and what `rtol`, given SMA-based formulas can't match the reference exactly. *Recommendation:* ≥5/pool, `rtol 1e-3` for exact ops, exclude SMA-based from tight tolerance. **RESOLVED: принято, 04-05 Task 3 (+ взвешивание выборки к формулам с низкой уверенностью из inventory).**
4. **Report location.** `experiments/seed_pools/` (matches offline-artifact convention) vs `docs/`. *Recommendation:* `experiments/seed_pools/validation_report.{json,md}`. **RESOLVED: принято, 04-05.**
5. **`returns` fidelity for Alpha101.** `ret` (total return) vs `close.pct_change()` (price return). *Recommendation:* `close.pct_change()` for paper fidelity; note the choice in each seed docstring. **RESOLVED: принято, 04-03 (returns = close.pct_change(), фиксируется в докстрингах).**

## Sources

### Primary (HIGH)
- `[VERIFIED]` `data/panel/train.parquet` — schema, index, `value≈close×volume` (0.9998), field NaN fractions, universe sizes (this session).
- `[VERIFIED]` `src/alpha_factors/{helper.py, validate.py, context.py, initial_programs/seed_*.py}`, `src/foundation/{panel_loader.py, splits.py}`, `src/factor_research/leakcheck.py`, `src/gigaevo_core/gigaevo/programs/constants.py`, `.../problems/initial_loaders.py`, `.../entrypoint/default_pipelines.py`, `.../programs/stages/python_executors/execution.py`, `tests/test_new_operators.py` — seed contract, guards, loader glob, import path (this session).
- `[VERIFIED: Context7 /microsoft/qlib]` — Slope/Resi/IdxMax/IdxMin/Rank operator semantics.
- `[CITED: arXiv:1601.00991 PDF]` — Alpha101 operator glossary + exact industry list (18) and cap list (1), parsed from the extracted text this session.

### Secondary (MEDIUM)
- `[CITED: raw.githubusercontent.com/microsoft/qlib/main/qlib/contrib/data/loader.py]` — Alpha158 family expressions, windows [5,10,20,30,60], OHLCV+vwap-only (WebFetch summary).
- `[CITED: github.com/wpwpwpwpwpwpwpwpwp/Alpha-101-GTJA-191/GTJA_Alpha191.py]` — GTJA field set, operator implementations, benchmark formulas #75/#182, known quality issues (WebFetch summary).
- `[VERIFIED: repo listing]` — no LICENSE file in the reference repo (WebFetch).
- `[VERIFIED: .venv]` — pandas 2.2.2 lacks `pd.ewma`/`pd.rolling_corr`; qlib not installed.

## Metadata

**Confidence breakdown:**
- Panel schema / seed contract / machinery: **HIGH** — read directly from source & parquet.
- Alpha158 inventory: **HIGH** — qlib loader + Context7 operator semantics; 158 = 9+4+145 confirmed.
- Alpha101 inventory: **HIGH** — glossary + industry/cap counts parsed from the paper PDF.
- Alpha191 inventory: **MEDIUM** — reference summary + domain knowledge; full per-formula audit deferred to Wave-0.
- Operator kit / harness design: **HIGH** — grounded in existing `helper.py`/`leakcheck.py`/test patterns.
- Licensing: **MEDIUM-HIGH** — reference clearly unlicensed; qlib MIT to reconfirm at port.

**Research date:** 2026-07-17
**Valid until:** ~2026-08-17 (stable domain; qlib `main` loader could shift — re-pin the exact expressions when porting).
