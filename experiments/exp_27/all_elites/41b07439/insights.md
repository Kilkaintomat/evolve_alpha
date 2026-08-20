# Factor `41b07439` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6b830db3`; explore=`3dd5907b`; inspirations=`d7fb19ef`, `b0fa8e9e`

## Why this mutation
The current factor suffers from excessive turnover and high correlation to market styles. By replacing the 60-day EMA with a 20-day DECAYLINEAR, we improve signal responsiveness and reduce lag, while introducing a volume-price interaction (Turnover/Median Turnover) replaces the overly restrictive Amihud filter to capture genuine microstructure liquidity anomalies.

## Insights used
- turnover_optimization
- mechanism_tuning
- strategy_mutation

## Concrete changes from the parent
1. **Replaced high-lag EMA(60) smoothing with 20-day DECAYLINEAR temporal decay to reduce signal churn and improve turnover regularizer efficiency.** — High turnover metrics (31.2) were damaging fitness. Shortening the decay horizon and using linear decay instead of exponential smoothing reduces lag-induced turnover without sacrificing predictive alpha.
2. **Introduced a relative volume weighting (turnover / rolling 60-day median turnover) to replace the brittle Amihud liquidity filter.** — The Amihud filter was too exclusionary. Relative volume captures abnormal trading activity (a proxy for structural information diffusion) and provides a smoother, more continuous cross-sectional signal.
3. **Standardized the Parkinson-volatility scaling factor by using a moving average of the range, ensuring robust volatility adjustment before signal normalization.** — Volatility scaling is crucial for the Martin ratio; ensuring the normalization is stable across regimes prevents spikes in the signal during high-volatility market periods.

