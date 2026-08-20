# Factor `6c795dbf` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`41b2adb7`; explore=`45637f83`; inspirations=`bee5edcc`, `fbb84f6c`

## Why this mutation
The signal currently suffers from high turnover and inconsistency across time periods, indicated by the high signal turnover and negative martin_recency. I am introducing a volatility-weighted momentum mechanism and a more responsive liquidity filter using daily turnover to reduce churn while maintaining market-regime sensitivity, addressing the identified rigidities.

## Insights used
- turnover_reduction
- strategy_mutation
- volatility_scaling

## Concrete changes from the parent
1. **Implemented volatility-normalized momentum using price-volume conviction and replaced the static EMA macro filter with a dynamic range-based volatility gate.** — Normalizing the trend signal by daily volatility ensures that alpha is extracted primarily from high-conviction moves rather than noise; this addresses the negative martin_recency by ensuring more consistent risk-adjusted returns.
2. **Swapped explicit turnover weighting for a cross-sectional ZSCORE to enforce stationarity and reduced the decay window to improve signal responsiveness.** — Forcing the signal into a cross-sectional stationary distribution (ZSCORE) while shortening the decay reduces the signal churn and improves the ic_decay_horizon, leading to more stable, less costly ranking updates.

