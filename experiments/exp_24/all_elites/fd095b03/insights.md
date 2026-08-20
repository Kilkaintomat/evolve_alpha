# Factor `fd095b03` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5dd53a7c`; explore=`73a66489`; inspirations=`d47af0b4`, `f447400e`

## Why this mutation
I am integrating a new overnight gap mean-reversion component to orthogonalize the current beta-residual strategy and applying a volatility-weighted momentum filter to improve signal consistency. These changes address the poor Martin ratio and high turnover constraints identified in the lineage.

## Insights used
- mechanism_exploration
- strategy_mutation
- turnover_tuning

## Concrete changes from the parent
1. **Integrated an overnight gap mean-reversion component (log(open/previous close)) to diversify alpha sources.** — Adding a mean-reverting gap component helps orthogonalize the strategy against the beta-residual momentum, potentially improving the Sharpe ratio and reducing style correlation.
2. **Replaced the inverse Parkinson stability scaler with a volatility-weighted momentum adjustment using the Parkinson ratio as a noise filter.** — This allows the factor to dynamically dampen signals in high-volatility, noisy regimes, which should stabilize performance and improve the Martin ratio.
3. **Relaxed the autoregressive penalty weight from 0.4 to 0.2 and increased the decay window to reduce turnover.** — The previous penalty was overly aggressive for the signal's information horizon, causing excessive turnover; this adjustment aims to improve the turnover regularizer without losing signal persistence.

