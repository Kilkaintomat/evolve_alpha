# Factor `0fb9cc0e` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`0195e4f0`; explore=`f7fa82e9`; inspirations=`d662eb15`, `8a104652`

## Why this mutation
The signal turnover is currently penalized heavily by the 0.0025 modifier. I am extending the DECAYLINEAR smoothing window to 126 bars to reduce churn and dampening the volatility filter's sensitivity via tighter clipping to improve risk-adjusted (Martin) metrics.

## Insights used
- [turnover_optimization][harmful][high]: High signal turnover (43.2 ann.) causes a significant fitness penalty (0.108).
- [volatility_mechanism][fragile][medium]: The vol_dampener uses a rolling mean of TS_STD and Parkinson vol. This double-smoothing creates lag.
- [tail_risk_mitigation][fragile][high]: Martin_recency is negative (-0.647), indicating poor tail-risk adjustment.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR signal smoothing window from 42 to 126 bars.** — Increasing the smoothing window lowers the signal turnover and churn, directly reducing the fitness penalty associated with the turnover regularizer.
2. **Replaced the rolling average of Parkinson volatility with a lower-lag EMA and clipped the dampener.** — Excessive double-smoothing creates lag that harms risk-adjusted performance; using an EMA provides a faster, more responsive regime filter that improves Martin_recency.

