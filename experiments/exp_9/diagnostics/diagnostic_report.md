# Diagnostic report — exp_9

## Decision tree (two axes)
L3s holdout (continuous signal weights, raw returns, honest frictions): overlay-alpha **Sharpe +1.56** (benchmark 0); vs-cash **Sharpe +0.16** (full r+spread on short gross, the tz excess-over-RUONIA convention).

**Verdict: SIGNAL ALIVE, BOOK BELOW THE CASH HURDLE — the cross-sectional alpha survives honest frictions on 2024+ (overlay Sharpe +1.56), but at the current rate regime a gross-1x dollar-neutral book cannot clear RUONIA+spread (vs-cash Sharpe +0.16). Repair MONETIZATION (gross, turnover, carry-aware selection) AND keep improving signal strength; the selection layer still needs the RankICIR repair (see transfer)**

L0 reproduction of the stored idealized diagnostic: {'stored': 1.8645353980830266, 'recomputed': 1.8645353980830266, 'abs_diff': 0.0, 'ok': True}

## LS ladder (each rung changes one thing)

| rung | holdout Sharpe | research Sharpe | note |
|---|---|---|---|
| L0_resid_continuous | +1.86 | +1.29 | reproduction of the stored idealized LS diagnostic |
| L1_raw_continuous | +1.73 | +1.28 | L0 -> raw returns: removes the residual (beta-stripped) attribution |
| L2_raw_topk | +1.41 | +1.27 | L1 -> equal-weight top/bottom 20% book |
| L3_raw_topk_frictions | +1.29 | +1.16 | L2 + spread-only carry + 0.13*div short penalty: overlay-alpha view (benchmark 0) |
| L3s_raw_continuous_frictions | +1.56 | +1.14 | HEADLINE: target book, honest frictions. sharpe = overlay alpha (benchmark 0); sharpe_vs_cash = full r+spread on short gross, the excess-over-RUONIA convention the ТЗ book is scored on |
| L4_tzsim_signal_fixed | +0.12 | +0.75 | real execution engine, continuous signal weights, fixed params (integer cash, 1% step, T+1 fills) |
| L5_tzsim_topk10_fixed | +0.32 | +0.66 | real engine, discrete top-10 LS book, fixed params |
| L6_stored_walkforward | -0.36 | +0.53 | stored tuned walk-forward card (excess-over-RUONIA Sharpe), not recomputed |

## Fitness -> selection transfer (Spearman, unique factors)

| pair | rho | 95% CI | n |
|---|---|---|---|
| fit_fitness->v1_calmar_val | -0.058 | [-0.215, +0.096] | 162 |
| fit_fitness->v1_rank_icir_val | -0.304 | [-0.454, -0.151] | 162 |
| fit_calmar->v1_calmar_val | -0.058 | [-0.215, +0.096] | 162 |
| fit_rank_ic->v1_rank_ic_val | -0.047 | [-0.201, +0.110] | 162 |
| fit_rank_icir->v1_rank_icir_val | -0.074 | [-0.231, +0.084] | 162 |
| fit_rank_icir->v1_calmar_val | +0.011 | [-0.142, +0.160] | 162 |

V1 recompute check: {'n': 162, 'max_abs_diff': 0.0}
V2 summary: {'rank_ic_v2_mean_all': 0.0022661086765818975, 'rank_ic_v2_mean_admitted': 0.021313890563861182, 'rank_icir_v2_mean_admitted': 0.10698734994434748}

### Adjacent-window transfer V1 (2020-22) -> V2 (2023)

| pair | rho | n |
|---|---|---|
| v1_rank_ic_val->rank_ic_v2 | +0.714 | 162 |
| v1_rank_ic_val->rank_icir_v2 | +0.712 | 162 |
| v1_rank_icir_val->rank_ic_v2 | +0.715 | 162 |
| v1_rank_icir_val->rank_icir_v2 | +0.714 | 162 |
| v1_calmar_val->rank_ic_v2 | +0.510 | 162 |
| v1_calmar_val->rank_icir_v2 | +0.506 | 162 |

Implication: rank-IC metrics DO transfer between adjacent windows (rho ~0.7) while NOTHING measured on the 2014-2019 fit span predicts V1 (table above). The evolution is blind not because of the metric alone but because of the span it is scored on (4-32 names, another rate/market regime). A RankICIR fitness must be computed on recent data (rolling or recency-weighted) to give the search any signal.

### Holdout RankIC (admitted + composite, burned ids only)

| id | v1 | v2 | test |
|---|---|---|---|
| c5be2ca0 | +0.0274 | +0.0228 | +0.0167 |
| f9baffb6 | +0.0260 | -0.0009 | +0.0180 |
| 33575eb9 | +0.0241 | +0.0259 | +0.0313 |
| 32306edf | +0.0241 | +0.0166 | +0.0181 |
| 1da41778 | +0.0350 | +0.0157 | +0.0306 |
| 9ac694c3 | +0.0249 | +0.0275 | +0.0160 |
| 170dbf01 | +0.0354 | +0.0415 | +0.0399 |
| composit | n/a | n/a | +0.0354 |

## Champion holdout PnL decomposition (instrumented rerun)

Reproduced bit-for-bit: False (max |Δequity| 2.38e-07 RUB; cash identity residual 4.19e-07 RUB)

Annualized contributions (fraction of equity):

- ruonia_pnl: +17.24%
- div_long: +10.33%
- div_short: -1.40%
- borrow_cost: -19.10%
- fee: -3.48%
- price_pnl: +8.48%

Gross exposure mean 1.98 (long 1.00 / short 0.98); annual turnover 115.7x; top_k schedule {'10': 13, '20': 5, '30': 3}
~99% cash is partly mechanical for an LS book: short-sale proceeds sit in cash (cash ≈ equity + short_mv − long_mv); judge exposure by gross_frac, not cash_frac

## Sensitivities (fixed-parameter reruns of the composite)

| config | Sharpe | Calmar | PnL | turnover |
|---|---|---|---|---|
| holdout_signalLS_ema0_th1pct | +0.12 | +3.83 | +55.1% | 22.1 |
| holdout_signalLS_ema0_th2pct | -0.20 | +3.08 | +48.3% | 10.0 |
| holdout_signalLS_ema5_th1pct | -0.25 | +2.66 | +46.9% | 9.7 |
| holdout_signalLS_ema5_th2pct | -0.41 | +3.67 | +44.3% | 5.8 |
| holdout_signalLS_ema10_th1pct | -0.46 | +2.37 | +42.5% | 7.6 |
| holdout_signalLS_ema10_th2pct | -0.53 | +2.56 | +41.8% | 4.9 |
| holdout_top3_long | +0.01 | +0.97 | +47.4% | 56.5 |
| holdout_top3_long_short | +0.62 | +1.94 | +94.8% | 119.4 |
| holdout_top5_long | -0.13 | +0.36 | +28.2% | 73.9 |
| holdout_top5_long_short | +0.87 | +1.98 | +136.7% | 165.1 |
| holdout_top10_long | -0.59 | +0.01 | +1.1% | 58.4 |
| holdout_top10_long_short | +0.32 | +1.25 | +68.6% | 126.5 |
| research_signalLS_ema0_th1pct | +0.75 | +0.97 | +327.4% | 34.3 |
| research_signalLS_ema0_th2pct | +0.78 | +1.02 | +332.7% | 20.0 |
| research_signalLS_ema5_th1pct | +0.65 | +0.80 | +297.0% | 13.5 |
| research_signalLS_ema5_th2pct | +0.70 | +1.01 | +305.2% | 8.8 |
| research_signalLS_ema10_th1pct | +0.60 | +0.71 | +277.0% | 9.6 |
| research_signalLS_ema10_th2pct | +0.58 | +0.72 | +266.3% | 6.7 |
| research_top3_long | +1.16 | +1.22 | +1777.5% | 51.8 |
| research_top3_long_short | +0.75 | +0.64 | +814.5% | 107.1 |
| research_top5_long | +1.08 | +0.95 | +2902.1% | 68.4 |
| research_top5_long_short | +0.79 | +0.65 | +1163.9% | 143.4 |
| research_top10_long | +1.00 | +0.77 | +1795.3% | 49.6 |
| research_top10_long_short | +0.66 | +0.46 | +539.7% | 103.4 |

holdout reruns widen exposure for the ALREADY-BURNED composite only; results steer process repair — any repaired config must re-qualify on V1/V2 before a future holdout look

## Provenance
- protocol: beta_window_bars=250|combiner=rolling_linear|exec_lag_bars=2|factor_window=rolling_no_fixation|horizon_bars=1|lag=decide_t_trade_t1_close|normalization=rolling_zscore|resample=1d|residual_beta=rolling_no_fixation
- stored numbers come from champion/test_metrics.json; recomputed numbers from this diagnostics run (see the JSON files next to this report)
- holdout exposure limited to the admitted ids + composite (already burned); nothing here may feed a future selection
