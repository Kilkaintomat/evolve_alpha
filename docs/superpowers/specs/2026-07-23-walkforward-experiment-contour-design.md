# Walk-forward experiment contour — design

## Context

evolve_alpha currently evaluates alpha factors on fixed partitions (TRAIN 2013-2019 /
VAL 2020-2023 with a V1/V2 split / TEST 2024+) through three stages: per-factor
walk-forward fitness (`tz_walkforward`), pool-level statistical gates (`stage2`,
`run_stage2.py`), and a combiner + champion holdout (`stage3`, `run_stage3.py`). We want a
**new, separate experiment contour** that:

1. re-partitions into FIT 2014-2021 / VAL 2022-2023 / TEST 2024+ without breaking the
   existing exp11/12 comparability;
2. selects factors that are good **across all walk-forward blocks over the whole FIT**
   (cross-block consistency), not on any single short window;
3. uses `net_pnl − λ·ulcer` as fitness and reports all metrics **absolute per-portfolio**;
4. loosens the statistical gates in the one place the past holdouts say is safe (the
   multiplicity/DSR gate) while keeping the cross-regime gates that actually predict OOS;
5. standardizes evolution plots on the `plot_evo_children` style and removes the old
   per-epoch auto-plots;
6. reorganizes `experiments/exp_NN/` into logical stage-based subfolders.

Almost every piece already exists; this is largely a re-partition + re-wire, not new
machinery. The grounding below cites the existing components to reuse.

## Decisions locked with the user
- Partitions: **FIT 2014-01-01→2021-12-31 / VAL 2022-01-01→2023-12-31 / TEST 2024-01-01+**.
- Selection: over the **whole FIT**, factors good across **all** per-window val/test blocks;
  stat tests run **once on the full FIT series** (~1900 obs), never on a 30-obs window.
- Walk-forward window sizes: chosen here (lookback 252 / test 63 / step 63).
- Fitness: `net_pnl − λ·ulcer`, λ = 12.4 (light penalty; the exp16 operating value).
- Gates: relax DSR (0.95→0.5) + t_NW≥2.0; keep `fit_cal>0`, make `stab9y≥0.6` hard, add a
  block-consistency gate. Correlation dedup 0.70.
- Plots: children-style standard; remove old per-epoch auto-plots; shrink Image-1 legend to
  bottom-right.
- Experiment directory: logical stage-based subfolders.

## Architecture (8 components)

### 1. Partition boundaries (env-configurable; separate contour)
`src/foundation/splits.py` hardcodes `TRAIN_END`/`VAL_START`/`VAL_END`/`V1_END`/`V2_START`
at import (splits.py:31-45). Make them env-overridable (`ALPHA_TRAIN_END`, `ALPHA_VAL_START`,
`ALPHA_VAL_END`, `ALPHA_V1_END`, `ALPHA_V2_START`) with the current values as defaults, so the
old contour is unchanged and the new contour sets FIT/VAL/TEST via env. `GATE_START/END`
already read env (splits.py:55-56). `SIM_START` stays 2014-01-01 (already matches FIT start).
The walk-forward slices the panel by date at call time (`sim_start`/`sim_stop` args), so no
re-sliced parquet is required; TEST stays locked behind `ALPHA_PARTITION` (panel_loader.py:38).
Confirm `V1_END`/`V2_START` land inside the new VAL window so the stage3 combiner race and the
stage2 gate window evaluate the same dates (the one inconsistency flagged: stage3 uses the
hardcoded V1/V2 at run_stage3.py:372-374, stage2 uses `GATE_*`).

### 2. Walk-forward window sizes
Change `tz_walkforward.py:28-30` (`MINI_TRAIN=70, VAL=30, MINITEST=30`) to configurable
sizes with new defaults for this contour: **lookback 252 (strategy-tuning: top-k/threshold
grid over a full year), traded/test block 63 (one quarter), step 63**. Over FIT this yields
~30 non-overlapping quarterly OOS blocks — enough for cross-block consistency stats, each
block long enough for a meaningful ulcer/MDD. Keep per-window strategy re-tuning (top-k grid,
switch hysteresis) and the single stitched, stateful equity curve. Expose the sizes via env
(`ALPHA_WF_LOOKBACK`, `ALPHA_WF_TEST`, `ALPHA_WF_STEP`) so monthly (21) stays available.

### 3. FIT walk-forward + fitness + selection (core)
Per factor, run the walk-forward over the whole FIT → stitched curve + a sequence of ~30
quarterly blocks. Add `ulcer` and the `net_pnl − λ·ulcer` fitness to the walk-forward metric
card (`tz_metrics`, tz_walkforward.py:121-143): today the ulcer fitness lives only in the
single-pass TK book (`alpha_factors_tk_ulcer/validate.py:444-445`); wire the same
`net_pnl − TK_ULCER_LAMBDA·ulcer` onto the stitched walk-forward equity (ulcer =
`sqrt(mean((path/cummax−1)²))`, topk_sim.py:39-45), λ via `ALPHA_ULCER_LAMBDA` (12.4).

Selection runs **once on the full FIT series** and combines:
- Relaxed multiplicity: `t_NW ≥ 2.0`, `DSR ≥ 0.5` (down from 0.95).
- Cross-block consistency (the "good across all blocks" requirement): fraction of quarterly
  blocks with `net_pnl > 0` ≥ 0.55; `stab9y ≥ 0.6` (IC sign consistent across 2014-2021
  years, `cross_span_ic_stability`, pool.py:633) as a **hard** gate; `fit_cal > 0`
  (`fit_consistency_gate`, pool.py:600); a worst-block MDD ceiling.
- Independence: correlation dedup / clustering at 0.70 (`admit`/`cluster_library`,
  pool.py:31,222).
- Ranking: `net_pnl − λ·ulcer` fitness.
Reuse `factor_research/pool.py` gates and `run_stage2.py`; add the block-consistency metric
and promote `stab9y` to hard for this preset.

### 4. Gate policy (evidence-based relaxation)
New gate preset (e.g. `wf_relaxed`) in `run_stage2.py:201-209`: `tstat_gate=2.0`,
`dsr_gate=0.5`, `autocorr_gate=0.7`, `fdr_q=0.10`, **`stab9y` hard**, `fit_cal>0` hard,
block-consistency hard. Rationale from the committed holdouts: strict `DSR≥0.95` is the
binding gate that kills strong t>3 factors (DSR 0.86-0.94) yet does NOT correlate with OOS
failure; the gates that do are `fit_cal`/`stab9y`. On the 2024+ holdout the loose ensemble
runs posted Sharpe 0.8-1.6 / Calmar 2.4-3.3, while the starved exp_9 (7/162 admitted) went
Sharpe −0.36 (`IR≈IC·√B`). Caveat to record: exp_15/16 never opened their holdout, so this
loosening is directional on the topk-book contour.

### 5. VAL 2022-2023 → TEST 2024+
VAL: run the FIT-selected independent factors + best mixes over VAL (out of sample); rank by
the same block-consistency + `net_pnl − λ·ulcer`; pick the best independent factors and the
best mix. TEST (opened once): run the VAL-chosen champion; pass criterion = "the VAL pattern
repeated" — same sign and metrics within a band of VAL (Sharpe>0, Calmar>0, not worse than a
set fraction of VAL). Write a `UNLOCKED_ONCE.flag`. Reuse `run_stage3.py` combiner race
(V2/2023) + champion holdout (TEST), which already unlock TEST exactly once
(run_stage3.py:549-567).

### 6. Portfolio + metrics
Long-only top-k=10, drop-n=1, commission 3 bp both legs, T+1 fills, dividends ×0.87 — the TK
book (`simulate_topk_dropout`, topk_sim.py) the ulcer fitness already uses. RUONIA yield on
idle cash is an optional knob (`ALPHA_TK_RUONIA`, default off to match exp15/16). All six
metrics (pnl/sharpe/calmar/mdd/sortino/cagr) are already computed absolute per-portfolio
(scoring.py, topk_sim.py, report.py) — keep as-is; benchmark-relative (beta,
return_vs_benchmark) remain separate opt-in diagnostics.

### 7. Plotting
Remove the old per-epoch auto-plots (`scripts/plot_epoch_metrics.py` → `fitness_by_epoch.png`,
`metrics_by_epoch.png`) from the automatic postrun. Standardize on `scripts/plot_evo_children.py`
→ `evo_children.png` (per-candidate fitness scatter + best-fitness step line + validity
funnel; **legend smaller, bottom-right**) and `metrics_children.png` (grid: PnL/Sharpe/Calmar/
MDD/Ulcer/Martin/RankIC/coverage/cumulative-valid). Per-champion plots (backtest_*, ic_decay_*,
stability_*) stay. Update the postrun scripts to call only the kept plotters and write into the
new layout (§8).

### 8. `experiments/exp_NN/` directory structure
```
exp_NN/
  config/      run config snapshot: hydra cfg, launch command, git sha, partition bounds, lambda, gate preset
  archive/     terminal MAP-Elites archive (was all_elites/), manifest.json
  fit/
    evolution/ evo_children.png, metrics_children.png
    selection/ stage2_report.{json,md}, admitted.json, gate diagnostics
    library/   selected independent factors + mixes (code + metrics)
    backtests/ backtest_*.png, ic_decay_*, stability_*
  val/         metrics.{json,md}, plots/, chosen.json
  test/        metrics.{json,md}, plots/, UNLOCKED_ONCE.flag
  reports/     final md/pdf
  logs/        run/watcher/postrun (moved from experiments/logs/)
```
Update `scripts/build_experiment.py` and the postrun scripts to emit this layout. Provide a
one-shot migrator for existing exp dirs (optional; new contour writes the layout natively).

## Data flow
evolution (FIT fitness = net_pnl−λ·ulcer via walk-forward) → terminal archive → stage2
selection on full FIT series (relaxed multiplicity + hard cross-block/regime gates + 0.70
dedup) → FIT library (independent factors + mixes) → VAL re-rank/choose → TEST champion
(once) → reports + children-style plots, all under the stage-based `exp_NN/` layout.

## Reuse (do not rebuild)
- `tz_walkforward.run_walkforward` (windows, stitched curve, per-window tuning) — add
  ulcer + net_pnl−λ·ulcer to `tz_metrics`, make window sizes configurable.
- `alpha_factors_tk_ulcer/validate.py` fitness formula (net_pnl − λ·ulcer) and `topk_sim`
  book/metrics.
- `factor_research/pool.py` gates (t_NW, DSR, stab9y, fit_cal, dedup, PBO) and
  `run_stage2.py` presets — add `wf_relaxed` preset + block-consistency metric.
- `run_stage3.py` combiner race + one-time TEST unlock.
- `scripts/plot_evo_children.py` (children plots) + legend tweak.
- `scripts/build_experiment.py` + postrun scripts — retarget to the new layout.

## Verification
- New partitions: assert FIT/VAL/TEST bounds resolve from env; the old-default run still
  produces the 2013-19/20-23/24 boundaries (exp11/12 unaffected).
- Window sizes: a smoke walk-forward over FIT yields ~30 quarterly blocks; per-block metrics
  populate; stitched curve continuous.
- Fitness: `net_pnl − λ·ulcer` on the walk-forward curve matches a manual computation on the
  stitched equity for a sample factor.
- Selection: `run_stage2.py --gates wf_relaxed` on a past archive admits more than
  `paper_strict` but rejects the known OOS-fragile factors (e.g. exp_15 `0f58c924` stab9y
  0.56 must fail); block-consistency and stab9y are hard.
- VAL→TEST: champion runs on VAL then TEST once; `UNLOCKED_ONCE.flag` written; TEST
  pass-criterion evaluated and reported, not gated during selection.
- Plots: postrun produces `evo_children.png` (legend bottom-right, smaller) + `metrics_children.png`;
  no `fitness_by_epoch.png`/`metrics_by_epoch.png` emitted.
- Layout: a fresh run writes `config/ archive/ fit/{evolution,selection,library,backtests}/
  val/ test/ reports/ logs/`; no flat `plots/` dump.

## Out of scope
- Re-running full exp11/12 under the new contour (comparability run, not a gate).
- Changing `GREATER`/`LESS` NaN semantics or the seed pools (separate, done task).
