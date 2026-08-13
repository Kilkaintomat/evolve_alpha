# Factor `89cc8cc7` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`80a912da`; explore=`0add1636`; inspirations=`cd606ac9`, `e5cf3ba2`

## Why this mutation
I am integrating a dynamic regime-switching mechanism using a 60-day rolling vol-of-vol proxy to modulate the residual momentum signal, addressing the inconsistency noted in martin_recency. Simultaneously, I am relaxing the liquidity gate sigmoid factor to prevent over-filtering during volatility spikes and reducing signal smoothing to improve short-term responsiveness.

## Insights used
- strategy_mutation
- policy_bias_optimization
- threshold_tuning
- turnover_regularization

## Concrete changes from the parent
1. **Introduced a volatility-regime modulation using the Parkinson range volatility normalized by a 60-day rolling mean.** — This allows the strategy to dampen exposure when local volatility spikes, addressing the observed drawdown inconsistency (Martin ratio) and providing a more structural signal than fixed coefficients.
2. **Relaxed the Amihud sigmoid gate intensity from 10.0 to 5.0.** — Reducing the gate sensitivity prevents discarding useful liquid stocks during high-volatility regimes, improving coverage and RankIC during turbulent market phases.
3. **Shortened the final signal smoothing window from a 20-day decay to a 10-day EMA.** — High factor autocorrelation (0.980) suggests the signal is too sluggish; reducing the smoothing window improves signal responsiveness to short-term residual returns without causing excessive churn.

