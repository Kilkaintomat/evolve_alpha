# Factor `3c92e39f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`19095e48`; explore=`608f768d`; inspirations=`776b9f9d`, `53e2ed4b`

## Why this mutation
Used guided innovation to improve the signal-to-noise ratio by replacing the brittle binary regime gate with a continuous sigmoid mapping and introduced a volatility-scaling term to improve cross-sectional stability and risk-adjusted performance. These changes address the harmful Martin ratio and high turnover issues identified in the lineage while preserving the structural alpha mechanism.

## Insights used
- [strategy_mutation] (beneficial) (medium)
- [risk_management] (fragile) (high)
- [mechanistic_improvement] (beneficial) (high)

## Concrete changes from the parent
1. **Replaced binary regime gating with a continuous sigmoid scaling function.** — Binary gates create abrupt signal reversals that increase turnover and noise. A sigmoid mapping allows for a gradual transition in regime conditioning, reducing volatility in the ranking and improving signal stability.
2. **Introduced volatility scaling using inverse rolling standard deviation to penalize high-instability regimes.** — Directly scaling by inverse volatility helps dampen signals in regimes where price data is noisy or unreliable, which directly addresses the poor Martin ratio and high drawdown metrics.
3. **Replaced raw illiquidity with a LOG-bounded transformation.** — Amihud illiquidity is highly skewed and prone to outliers. Logarithmic transformation bounds these values, leading to a more robust cross-sectional distribution and better signal ranking.

