# Factor `202d22cd` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`af7c81a8`; explore=`a53b1fe3`; inspirations=`aea206d9`, `a5ab777b`

## Why this mutation
The parent factor was suffering from excessive churn due to a short 20-day decay window and sensitive volatility dampeners. I extended the smoothing horizon to 60 days and replaced the sensitive ZSCORE-based dampener with a more robust RANK-based logic to stabilize turnover and improve the turnover regularizer penalty.

## Insights used
- strategy_mutation: High turnover (74.6) is severely penalizing the fitness (turnover_reg: 0.186). The 20-bar DECAYLINEAR smoothing is insufficient. Extend the smoothing horizon to 60-120 bars to improve rank autocorrelation.
- policy_bias_optimization: The vol_dampener uses ZSCORE on Parkinson range volatility. This relative scaling is sensitive to outliers. Replace with a raw rolling standard deviation or percentile rank to increase robustness.
- policy_bias_optimization: The PV-divergence (TS_CORR 20) is adding churn. Increase the window to 60 days to stabilize the filter and reduce the raw autocorrelation of the signal.

## Concrete changes from the parent
1. **Extended decay and correlation windows from 20 to 60 bars.** — Increasing the smoothing horizon reduces signal jitter and turnover, which is critical given the high cost of trading and the regularizer penalty.
2. **Replaced ZSCORE-based volatility dampening with a RANK-based sigmoid transformation.** — ZSCORE is sensitive to outliers and regime shifts; RANK-based mapping provides a consistent, distribution-invariant dampening mechanism across the cross-section.

