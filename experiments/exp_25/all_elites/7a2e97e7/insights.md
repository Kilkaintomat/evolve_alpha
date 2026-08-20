# Factor `7a2e97e7` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`a23ea9e0`; explore=`0527afec`; inspirations=`1b347e06`, `1e725c2a`

## Why this mutation
The previous high-churn reversal signal was replaced by a smoother, regime-dependent liquidity pressure mechanism. By interacting Brent oil price trends with VWAP-relative pricing and applying aggressive EMA smoothing, this factor targets structural anomalies while respecting the turnover regularizer.

## Insights used
- The current factor is a high-churn, short-term reversal signal with an ic_decay_horizon of 1.0. High signal turnover (273.1) leads to excessive costs; replace with a lower-frequency mechanism.
- Current signal turnover (273.1) heavily penalizes fitness. Implement a smoothing mechanism like EMA or DECAYLINEAR on the final ranking to increase factor_autocorr_raw above 0.9.
- The factor relies solely on delta(close, 1), leading to a style clone of short-term reversal. Incorporate exogenous context fields like 'usdrub' or 'brent' to link price moves to macro trends.

## Concrete changes from the parent
1. **Replaced short-term price daily delta with a macro-conditional VWAP-relative pricing pressure signal.** — Moving from raw daily returns to VWAP deviations targets microstructural price discovery inefficiency while incorporating Brent oil trends provides a behavioral anchor.
2. **Implemented aggressive EMA smoothing (20-day window) on the final ranking.** — This reduces signal turnover and increases rank autocorrelation, aligning the signal's frequency with the required fitness penalty constraints.

