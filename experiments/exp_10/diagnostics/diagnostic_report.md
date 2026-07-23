# Diagnostic report — exp_10

## Fitness -> selection transfer (Spearman, unique factors)

| pair | rho | 95% CI | n |
|---|---|---|---|
| fit_fitness->v1_calmar_val | +0.350 | [+0.136, +0.518] | 99 |
| fit_fitness->v1_rank_icir_val | +0.053 | [-0.164, +0.261] | 99 |
| fit_calmar->v1_calmar_val | +0.041 | [-0.156, +0.225] | 99 |
| fit_rank_ic->v1_rank_ic_val | +0.455 | [+0.254, +0.615] | 99 |
| fit_rank_icir->v1_rank_icir_val | +0.417 | [+0.212, +0.581] | 99 |
| fit_rank_icir->v1_calmar_val | +0.381 | [+0.177, +0.548] | 99 |

V1 recompute check: {'n': 99, 'max_abs_diff': 0.008908292177364273}
V2 summary: {'rank_ic_v2_mean_all': -0.007498665504863834, 'rank_ic_v2_mean_admitted': nan, 'rank_icir_v2_mean_admitted': nan}

## Provenance
- protocol: beta_window_bars=250|combiner=rolling_linear|exec_lag_bars=2|factor_window=rolling_no_fixation|horizon_bars=1|lag=decide_t_trade_t1_close|normalization=rolling_zscore|resample=1d|residual_beta=rolling_no_fixation
- stored numbers come from champion/test_metrics.json; recomputed numbers from this diagnostics run (see the JSON files next to this report)
- holdout exposure limited to the admitted ids + composite (already burned); nothing here may feed a future selection
