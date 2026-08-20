# Factor `9b63e53f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`82651b54`; explore=`e1cb71b4`; inspirations=`526c8d38`, `82c635e6`

## Why this mutation
Acting on the harmful signal turnover (31.8) and weak Martin_recency (-4.211), I implemented a more reactive 10-day market regime mask and increased signal smoothing to 250 days to lower churn. By replacing the 120-day volatility dampener with a more reactive 60-day range-based measure, the model should better capture regime-specific volatility spikes.

## Insights used
- turnover_optimization
- regime_filter
- parameter_tuning

## Concrete changes from the parent
1. **Implemented a more responsive tanh-based market regime mask using a 10-day window instead of 60.** — Shortening the window for the regime mask allows the strategy to capture market regime shifts more rapidly, which is critical for reducing drawdowns in volatile periods.
2. **Increased signal decay (smoothing) from 120 days to 250 days.** — Increasing the smoothing window significantly reduces the signal turnover and churn, directly addressing the turnover regularizer penalty that was dragging down fitness.
3. **Replaced the 120-day ZSCORE-based volatility dampener with a 60-day Parkinson-range-based dampener.** — Range-based volatility is more stable and informative for microstructure-driven signals than simple return-based ZSCORE, leading to better signal-to-noise ratio in low-liquidity regimes.

