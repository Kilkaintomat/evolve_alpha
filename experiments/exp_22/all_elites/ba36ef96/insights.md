# Factor `ba36ef96` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`671ad0fc`; explore=`88784162`; inspirations=`1b718871`, `5d37ba9d`

## Why this mutation
The previous attempt at macro-conditioning via USDRUB introduced excessive signal lag and high autocorrelation. I have replaced the binary macro filter with a continuous lead-lag cross-sectional feature and refined the volatility scaling to a more responsive 5-day window to improve recency and RankICIR t-stats.

## Insights used
- [strategy_mutation][beneficial][high]
- [parameter_tuning][fragile][medium]
- [threshold_tuning][rigid][medium]

## Concrete changes from the parent
1. **Replaced the rigid USDRUB binary macro filter with a continuous lead-lag feature using lagged market returns.** — Binary filters create discontinuities in signal intensity and increase autocorrelation; continuous cross-sectional scaling provides a smoother and more robust mechanism for capturing market-wide lead-lag anomalies.
2. **Shortened the volatility scaling window for the Parkinson range from 20 to 5 days.** — A 20-day window is too slow for rapidly changing market regimes; a 5-day window improves responsiveness to transient volatility spikes and improves recency-weighted Sharpe performance.

