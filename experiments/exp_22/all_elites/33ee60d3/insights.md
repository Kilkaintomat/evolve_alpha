# Factor `33ee60d3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b37f8fc3`; explore=`04c6c84b`; inspirations=`1232d049`, `8cc6ed93`

## Why this mutation
The current factor suffers from extreme sluggishness and poor recency performance. By incorporating a path-quality momentum metric and a smoother, continuous macro-regime interaction, we aim to improve responsiveness while maintaining the structural integrity of the liquidity filter.

## Insights used
- High factor_autocorr_raw (0.976) and high ic_decay_horizon_raw (32.8) suggest the signal is too sluggish, leading to poor recent performance indicated by negative martin_recency (-0.261).
- Replace residual momentum with a path-quality metric, such as trend R^2 or volatility-adjusted returns, to differentiate the signal from crowded momentum clones.
- The USDRUB regime filter (usd_trend) binary multiplier (±1) creates sharp jumps in factor values. Consider a smoother sigmoid or continuous mapping to reduce volatility at regime flips.

## Concrete changes from the parent
1. **Replaced binary USDRUB regime multiplier with a smoothed tanh-based continuous mapping.** — Binary multipliers cause sudden, high-magnitude shifts in factor ranking that increase signal turnover. A continuous tanh-based regime modulation allows for a gradual transition of conviction as the FX trend evolves.
2. **Replaced standard 40-day EWMA residual momentum with a volatility-adjusted path-quality metric.** — Standard momentum is prone to overcrowding and low-quality trend signals. Adjusting by local volatility forces the model to favor paths with higher signal-to-noise ratios, enhancing cross-sectional robustness.
3. **Reduced EMA smoothing window on final alpha ranking from 12 to 5 days.** — The previous 12-day window was excessively long, contributing to the high autocorrelation and sluggishness. A 5-day window improves the decay horizon and responsiveness to recent market regimes.

