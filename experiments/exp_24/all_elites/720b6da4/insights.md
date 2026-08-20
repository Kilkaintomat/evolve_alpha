# Factor `720b6da4` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`19db83bc`; explore=`63bde5f8`; inspirations=`36fa4cd4`, `eb0abf12`

## Why this mutation
The signal was suffering from high turnover due to short lookbacks and excessive noise. To improve fitness, I replaced binary regime masks with a continuous ZSCORE-based weighting to improve coverage and signal stability, implemented a robust 'abnormal turnover' shock filter to replace inconsistent microstructure frictions, and increased smoothing lookbacks to meet the 10x turnover goal.

## Insights used
- turnover_reduction
- regime_filter_bias
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced binary regime filtering with a continuous ZSCORE-based volatility-normalized scaling.** — Binary masks (e.g., > 0.05 threshold) cause extreme coverage drops and missed alpha capture. Continuous scaling allows active management across all regimes while dampening signals during high-volatility periods.
2. **Introduced an 'abnormal turnover' shock factor using the ratio of daily turnover to its 20-day median.** — Previous liquidity frictions were static. This shock component captures sudden liquidity regime shifts, providing a more responsive and robust signal for high-volume names.
3. **Extended DECAYLINEAR smoothing windows from 300/120 to 500/250.** — The turnover was ~47x, heavily penalized. Increasing smoothing windows forces the model toward lower signal churn to achieve the <10x target without sacrificing long-term residual momentum.

