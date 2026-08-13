# Factor `92c58a5c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1870ab1e`; explore=`b8b9c7c1`; inspirations=`bad8bbe5`, `abbe9ffa`

## Why this mutation
I am replacing the rigid, hand-tuned composite weights with a non-linear, volatility-adaptive mechanism to reduce style crowding and stabilize performance consistency. By shifting from a static composite to a dynamic ensemble conditioned on microstructure friction and regime-based risk, I aim to improve the Martin ratio and reduce signal turnover.

## Insights used
- [policy_bias][rigid][medium]
- [strategy_mutation][beneficial][high]
- [strategy_mutation][fragile][high]

## Concrete changes from the parent
1. **Replaced static hand-tuned composite weights with a non-linear, volatility-weighted ensemble.** — Hand-tuned weights are susceptible to style clustering and overfitting. By using a non-linear ensemble weighted by a dynamic volatility dampener, we allow the signal to adapt its sensitivity to market regimes, reducing reliance on any single factor.
2. **Introduced ZSCORE-normalized microstructure dynamics to replace levels-based signals.** — Levels-based signals (like raw Amihud) are often non-stationary. Normalizing these by their cross-sectional ZSCORE ensures the factor remains robust even when market-wide liquidity conditions shift, improving the RankIC.

