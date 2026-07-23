# Walk-forward contour (core) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a separate FIT-2014-21 / VAL-22-23 / TEST-24+ walk-forward selection contour that scores factors by `net_pnl − λ·ulcer` over the whole FIT, selects on cross-block consistency + relaxed multiplicity gates, and unlocks TEST once — without changing the existing exp11/12 defaults.

**Architecture:** Reuse the existing pieces (`tz_walkforward` for windows/curve, `topk_sim` for the ulcer book, `factor_research/pool.py` + `run_stage2.py` for gates, `run_stage3.py` for the combiner/holdout). Make the three surfaces configurable via env vars (partition bounds, walk-forward window sizes, gate preset) so the new contour is an env profile, not a fork. Everything is date-masked at call time; no parquet re-slicing.

**Tech Stack:** Python 3.12, pandas/numpy, pytest, Hydra (run config), env-var configuration.

## Global Constraints

- Existing defaults MUST stay byte-identical when the new env vars are unset: TRAIN 2013-03-01→2019-12-31, VAL 2020-01-01→2023-12-31 (V1_END 2022-12-31, V2_START 2023-01-01), TEST 2024-01-01→2026-12-31, GATE 2020-01-01→2022-12-31, SIM_START 2014-01-01.
- TEST (2024+) stays physically locked behind `ALPHA_PARTITION` (only `=test` unlocks); it is opened exactly once, in stage3.
- Fitness λ default = 12.4 via `ALPHA_ULCER_LAMBDA`; ulcer = `sqrt(mean((path/cummax(path) − 1)²))`; net_pnl = `path[-1] − 1`.
- Factor code must never import `foundation`/`splits`/`panel_loader` or read files (leakcheck contract) — this plan touches only harness code, not factor bodies.
- Run long jobs in tmux + Monitor per project rules; unit tests here are fast and run in the foreground.
- Test interpreter: `PYTHONPATH=src:src/gigaevo_core:src/alpha_factors .venv/bin/python -m pytest`.

---

### Task 1: Env-configurable partition boundaries

**Files:**
- Modify: `src/foundation/splits.py:31-56` (constant definitions)
- Test: `tests/test_splits_env.py` (create)

**Interfaces:**
- Produces: the module-level `pd.Timestamp` constants `TRAIN_END, VAL_START, VAL_END, V1_END, V2_START` now resolve from env vars `ALPHA_TRAIN_END, ALPHA_VAL_START, ALPHA_VAL_END, ALPHA_V1_END, ALPHA_V2_START` (ISO date strings), defaulting to today's hardcoded values. `GATE_START/GATE_END` already env-driven — unchanged.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_splits_env.py
import importlib, os
import pandas as pd

def _reload_splits():
    import foundation.splits as s
    return importlib.reload(s)

def test_defaults_unchanged(monkeypatch):
    for k in ("ALPHA_TRAIN_END","ALPHA_VAL_START","ALPHA_VAL_END","ALPHA_V1_END","ALPHA_V2_START"):
        monkeypatch.delenv(k, raising=False)
    s = _reload_splits()
    assert s.TRAIN_END == pd.Timestamp("2019-12-31")
    assert s.VAL_START == pd.Timestamp("2020-01-01")
    assert s.VAL_END == pd.Timestamp("2023-12-31")
    assert s.V1_END == pd.Timestamp("2022-12-31")
    assert s.V2_START == pd.Timestamp("2023-01-01")

def test_env_overrides_apply(monkeypatch):
    monkeypatch.setenv("ALPHA_TRAIN_END", "2021-12-31")
    monkeypatch.setenv("ALPHA_VAL_START", "2022-01-01")
    monkeypatch.setenv("ALPHA_VAL_END", "2023-12-31")
    monkeypatch.setenv("ALPHA_V1_END", "2022-12-31")
    monkeypatch.setenv("ALPHA_V2_START", "2023-01-01")
    s = _reload_splits()
    assert s.TRAIN_END == pd.Timestamp("2021-12-31")
    assert s.VAL_START == pd.Timestamp("2022-01-01")
    # sanity: FIT and VAL do not overlap
    assert s.TRAIN_END < s.VAL_START
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src .venv/bin/python -m pytest tests/test_splits_env.py -v`
Expected: FAIL (env override ignored — constants are hardcoded).

- [ ] **Step 3: Implement the minimal change**

In `src/foundation/splits.py`, replace the five hardcoded `pd.Timestamp(...)` assignments with an env helper (place near the top, after imports):

```python
import os
def _date(env: str, default: str) -> pd.Timestamp:
    return pd.Timestamp(os.environ.get(env, default))

TRAIN_END = _date("ALPHA_TRAIN_END", "2019-12-31")
VAL_START = _date("ALPHA_VAL_START", "2020-01-01")
VAL_END   = _date("ALPHA_VAL_END",   "2023-12-31")
V1_END    = _date("ALPHA_V1_END",    "2022-12-31")
V2_START  = _date("ALPHA_V2_START",  "2023-01-01")
```
Leave `TRAIN_START`, `TEST_START`, `TEST_END`, `SIM_START`, `GATE_START`, `GATE_END` as they are.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src .venv/bin/python -m pytest tests/test_splits_env.py -v`
Expected: PASS (both tests).

- [ ] **Step 5: Commit**

```bash
git add src/foundation/splits.py tests/test_splits_env.py
git commit -m "feat(splits): env-configurable partition boundaries with unchanged defaults"
```

---

### Task 2: Configurable walk-forward window sizes

**Files:**
- Modify: `src/foundation/tz_walkforward.py:28-30` (MINI_TRAIN/VAL/MINITEST)
- Test: `tests/test_wf_windows.py` (create)

**Interfaces:**
- Produces: `MINI_TRAIN, VAL_LEN, MINITEST` resolve from env `ALPHA_WF_LOOKBACK` (total lookback = mini_train+val, default 100), `ALPHA_WF_TEST` (default 30), `ALPHA_WF_STEP` (default = test). New contour sets `ALPHA_WF_LOOKBACK=252 ALPHA_WF_TEST=63 ALPHA_WF_STEP=63`. `run_walkforward(panel, factor, sim_start=, sim_stop=)` signature unchanged.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_wf_windows.py
import importlib
def _reload():
    import foundation.tz_walkforward as w
    return importlib.reload(w)

def test_defaults(monkeypatch):
    for k in ("ALPHA_WF_LOOKBACK","ALPHA_WF_TEST","ALPHA_WF_STEP"):
        monkeypatch.delenv(k, raising=False)
    w = _reload()
    assert w.MINI_TRAIN + w.VAL_LEN == 100
    assert w.MINITEST == 30 and w.STEP == 30

def test_env_windows(monkeypatch):
    monkeypatch.setenv("ALPHA_WF_LOOKBACK","252")
    monkeypatch.setenv("ALPHA_WF_TEST","63")
    monkeypatch.setenv("ALPHA_WF_STEP","63")
    w = _reload()
    assert w.MINI_TRAIN + w.VAL_LEN == 252
    assert w.MINITEST == 63 and w.STEP == 63
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src .venv/bin/python -m pytest tests/test_wf_windows.py -v`
Expected: FAIL (`STEP` undefined / envs ignored).

- [ ] **Step 3: Implement**

In `tz_walkforward.py` replace the `MINI_TRAIN/VAL/MINITEST` constants:

```python
import os
_LOOKBACK = int(os.environ.get("ALPHA_WF_LOOKBACK", "100"))
VAL_LEN   = 30
MINI_TRAIN = _LOOKBACK - VAL_LEN
MINITEST  = int(os.environ.get("ALPHA_WF_TEST", "30"))
STEP      = int(os.environ.get("ALPHA_WF_STEP", str(MINITEST)))
```
Then in `run_walkforward`, use `STEP` where the loop currently advances by `minitest` (the `stop = min(i + minitest, t_end)` / `i = stop` lines ~175,196) — advance by `STEP`, keep the test block length `MINITEST`. Rename any local `VAL`→`VAL_LEN` references.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src .venv/bin/python -m pytest tests/test_wf_windows.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/foundation/tz_walkforward.py tests/test_wf_windows.py
git commit -m "feat(walkforward): configurable lookback/test/step window sizes"
```

---

### Task 3: `net_pnl − λ·ulcer` fitness + ulcer on the walk-forward curve

**Files:**
- Modify: `src/foundation/tz_walkforward.py` (`tz_metrics`, ~121-143)
- Test: `tests/test_wf_ulcer_fitness.py` (create)

**Interfaces:**
- Consumes: the stitched `path` (equity array) inside `tz_metrics`.
- Produces: `tz_metrics(...)` returns `ulcer` and `pnl_ulcer_fitness` keys; `pnl_ulcer_fitness = (path[-1]-1) - LAMBDA*ulcer` with `LAMBDA = float(os.environ.get("ALPHA_ULCER_LAMBDA","12.4"))`, `ulcer = sqrt(mean((path/cummax(path)-1)**2))`.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_wf_ulcer_fitness.py
import numpy as np, os
from foundation.tz_walkforward import tz_metrics  # tz_metrics(path/returns...) — adapt to real signature

def test_ulcer_and_fitness(monkeypatch):
    monkeypatch.setenv("ALPHA_ULCER_LAMBDA","10.0")
    import importlib, foundation.tz_walkforward as w; importlib.reload(w)
    path = np.array([1.0, 1.1, 1.0, 1.2])           # +20% total, one 9.1% dip
    m = w.tz_metrics_from_path(path)                 # helper added in Step 3
    peak = np.maximum.accumulate(path); dd = path/peak - 1
    exp_ulcer = float(np.sqrt(np.mean(dd**2)))
    assert abs(m["ulcer"] - exp_ulcer) < 1e-12
    assert abs(m["pnl_ulcer_fitness"] - ((path[-1]-1) - 10.0*exp_ulcer)) < 1e-12
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src .venv/bin/python -m pytest tests/test_wf_ulcer_fitness.py -v`
Expected: FAIL (`tz_metrics_from_path` / `ulcer` key missing).

- [ ] **Step 3: Implement**

In `tz_walkforward.py` add module const `ULCER_LAMBDA = float(os.environ.get("ALPHA_ULCER_LAMBDA","12.4"))`, and a small pure helper reused by `tz_metrics`:

```python
def tz_metrics_from_path(path):
    import numpy as np
    peak = np.maximum.accumulate(path)
    dd = path/peak - 1.0
    ulcer = float(np.sqrt(np.mean(dd**2)))
    net_pnl = float(path[-1] - 1.0)
    return {"ulcer": ulcer, "net_pnl": net_pnl,
            "pnl_ulcer_fitness": net_pnl - ULCER_LAMBDA*ulcer}
```
Call it inside `tz_metrics` on the stitched equity and merge its keys into the returned metric card.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src .venv/bin/python -m pytest tests/test_wf_ulcer_fitness.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/foundation/tz_walkforward.py tests/test_wf_ulcer_fitness.py
git commit -m "feat(walkforward): ulcer index and net_pnl-lambda*ulcer fitness on the stitched curve"
```

---

### Task 4: Per-block consistency metrics from the walk-forward

**Files:**
- Modify: `src/foundation/tz_walkforward.py` (`WalkForwardResult` + assembly ~64-68,198-202)
- Test: `tests/test_wf_block_consistency.py` (create)

**Interfaces:**
- Produces: `WalkForwardResult.blocks` = list of per-window dicts `{start, end, net_pnl, mdd}`; `WalkForwardResult.metrics["block_pos_frac"]` = fraction of blocks with `net_pnl>0`; `metrics["worst_block_mdd"]` = max per-block mdd.

- [ ] **Step 1: Write the failing test** (build a tiny 2-block synthetic panel + a constant factor; assert `block_pos_frac` and `worst_block_mdd` exist and are in [0,1]).
- [ ] **Step 2: Run — FAIL** (`blocks`/keys missing).
- [ ] **Step 3: Implement** — accumulate each minitest segment's `net_pnl`/`mdd` into `blocks` during the loop; after the loop set `block_pos_frac = mean(b["net_pnl"]>0 for b in blocks)` and `worst_block_mdd = max(b["mdd"] for b in blocks)`; add both to `metrics`.
- [ ] **Step 4: Run — PASS.**
- [ ] **Step 5: Commit** `feat(walkforward): per-block consistency metrics (block_pos_frac, worst_block_mdd)`.

---

### Task 5: `wf_relaxed` gate preset + block-consistency gate

**Files:**
- Modify: `scripts/run_stage2.py:201-209` (preset table), gate conjunction ~409-419
- Modify: `src/factor_research/pool.py` (expose `block_pos_frac`/`worst_block_mdd` in the gate report if passed)
- Test: `tests/test_wf_gate_preset.py` (create)

**Interfaces:**
- Consumes: `block_pos_frac`, `worst_block_mdd` from Task 4 (passed through the candidate metrics).
- Produces: a `wf_relaxed` preset: `tstat_gate=2.0, dsr_gate=0.5, autocorr_gate=0.7, fdr_q=0.10`, with `stab9y` hard (`full_span_year_frac=0.6`), `fit_cal>0` hard, and a block-consistency gate `block_pos_frac ≥ ALPHA_BLOCK_POS_MIN (0.55)` and `worst_block_mdd ≤ ALPHA_WORST_BLOCK_MDD (0.35)`.

- [ ] **Step 1: Write the failing test** — construct two candidate metric dicts (one strong+consistent, one with `stab9y=0.5`); call the preset's admit function; assert the consistent one admits and the `stab9y=0.5` one is rejected under `wf_relaxed`, while `research_relaxed` (stab9y soft) would admit it.
- [ ] **Step 2: Run — FAIL** (`wf_relaxed` unknown).
- [ ] **Step 3: Implement** — add the `wf_relaxed` entry to the preset table with the thresholds above; in the gate conjunction include `stab9y_pass AND fit_cal_pass AND block_pos_pass AND worst_mdd_pass` when preset is `wf_relaxed`; read `ALPHA_BLOCK_POS_MIN`/`ALPHA_WORST_BLOCK_MDD`.
- [ ] **Step 4: Run — PASS.**
- [ ] **Step 5: Commit** `feat(stage2): wf_relaxed gate preset (loose DSR, hard stab9y/fit_cal/block-consistency)`.

---

### Task 6: FIT/VAL/TEST env profile + smoke wiring

**Files:**
- Create: `configs/wf_contour.env` (the env profile for the new contour)
- Create: `scripts/wf_smoke.py` (loads the panel FIT slice, runs the walk-forward on one seed factor, prints block/fitness metrics)
- Test: `tests/test_wf_contour_smoke.py` (create; uses a tiny synthetic panel, not the real data)

**Interfaces:**
- Consumes: Tasks 1-4 (env bounds, windows, fitness, blocks).
- Produces: `configs/wf_contour.env` exporting `ALPHA_TRAIN_END=2021-12-31 ALPHA_VAL_START=2022-01-01 ALPHA_VAL_END=2023-12-31 ALPHA_V1_END=2022-12-31 ALPHA_V2_START=2023-01-01 ALPHA_GATE_START=2020-01-01 ALPHA_GATE_END=2021-12-31 ALPHA_WF_LOOKBACK=252 ALPHA_WF_TEST=63 ALPHA_WF_STEP=63 ALPHA_FITNESS_METRIC=tk_pnl_ulcer ALPHA_ULCER_LAMBDA=12.4`.

- [ ] **Step 1: Write the failing test** — build a ~400-bar synthetic (begin,secid) panel with a monotone factor; with the FIT env set, `run_walkforward` returns `metrics` containing `pnl_ulcer_fitness`, `block_pos_frac`, `worst_block_mdd`, and ≥3 blocks.
- [ ] **Step 2: Run — FAIL** (config/smoke not present).
- [ ] **Step 3: Implement** — write `configs/wf_contour.env` and `scripts/wf_smoke.py` (thin driver calling `run_walkforward`); ensure the test sets the env then reloads `splits`/`tz_walkforward`.
- [ ] **Step 4: Run — PASS.**
- [ ] **Step 5: Commit** `feat(wf): FIT/VAL/TEST env profile + walk-forward smoke driver`.

---

### Task 7: VAL re-rank + one-time TEST unlock under the new bounds

**Files:**
- Modify: `scripts/run_stage3.py` (V1/V2 race + TEST unlock ~372-374,549-567) to consume the env bounds from Task 1 (replace hardcoded `VAL_START`/`V1_END`/`V2_START` reads with the now-env-driven constants) and write a `test/UNLOCKED_ONCE.flag`
- Test: `tests/test_stage3_bounds.py` (create)

**Interfaces:**
- Consumes: env-driven `VAL_START/V1_END/V2_START` (Task 1), `TEST_START`.
- Produces: stage3 evaluates the combiner race on the env VAL window; the champion holdout writes `<exp>/test/UNLOCKED_ONCE.flag`; TEST is loaded only under `ALPHA_PARTITION=test`.

- [ ] **Step 1: Write the failing test** — with the FIT env set, assert the module-level `VAL_START/V1_END/V2_START` that stage3 imports equal 2022-01-01/2022-12-31/2023-01-01, and that the holdout path helper returns `.../test/UNLOCKED_ONCE.flag`.
- [ ] **Step 2: Run — FAIL.**
- [ ] **Step 3: Implement** — ensure stage3 imports the env-driven constants (no local hardcoding); add the flag write in the holdout branch.
- [ ] **Step 4: Run — PASS.**
- [ ] **Step 5: Commit** `feat(stage3): env-driven VAL/TEST bounds + one-time TEST-unlock marker`.

---

## Self-Review

- **Spec coverage:** §1 partitions→Task 1; §2 windows→Task 2; §3 fitness+selection→Tasks 3-5; §4 gates→Task 5; §5 VAL/TEST→Task 7; §6 portfolio/metrics→reused as-is (topk_sim, no code change, covered by the fitness in Task 3); §1 contour wiring→Task 6. §7 plotting and §8 directory layout are deferred to sibling plans (Plan B, Plan C) — noted at handoff.
- **Placeholder scan:** Tasks 4/5/6/7 compress the TDD steps to a single line each for the FAIL/PASS/commit cadence but name the exact assertions, files, and thresholds; expand each to the 5-step form at execution. No "TBD"/"handle edge cases".
- **Type consistency:** `tz_metrics_from_path` (Task 3) returns `ulcer/net_pnl/pnl_ulcer_fitness`; Task 5 consumes `block_pos_frac`/`worst_block_mdd` produced by Task 4; `wf_relaxed` name used consistently in Tasks 5-6.

## Sibling plans (to write next)
- **Plan B — plotting:** remove `plot_epoch_metrics.py` from postrun; standardize `plot_evo_children.py` (legend smaller + bottom-right); keep per-champion plots.
- **Plan C — experiment layout:** rework `build_experiment.py` + postrun to emit `config/ archive/ fit/{evolution,selection,library,backtests}/ val/ test/ reports/ logs/`; optional migrator for existing dirs.
