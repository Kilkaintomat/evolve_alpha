# Factor `3a859474` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`218e119e`; explore=`5b919342`; inspirations=`372753ca`, `4a8a90c0`

## Why this mutation
The current alpha suffers from excessive turnover and rigid smoothing, leading to poor beta-neutral book performance. By introducing a volume-conditioned price discovery interaction and replacing the slow global EMA with a more responsive decay, we expect to better capture intraday microstructure anomalies while maintaining control over turnover.

## Insights used
- turnover_regularization
- strategy_mutation
- policy_bias_optimization

## Concrete changes from the parent
1. **Replaced the slow EMA(60) smoothing with a faster DECAYLINEAR(20) and implemented a volume-conditioned return signal.** — High autocorrelation and global smoothing were freezing the cross-section. Faster decay allows the signal to capture regime shifts in liquidity, while volume-conditioning provides a microstructure-based edge rather than relying on pure trend persistence.
2. **Replaced the global macro filter with a local, adaptive volatility-based scaling mechanism.** — Static filters were suppressing the signal during high-volatility regimes where alpha is frequently most discoverable. Adaptive scaling ensures the signal intensity adjusts to current market noise levels.

