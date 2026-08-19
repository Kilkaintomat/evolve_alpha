# Factor `988d0790` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`63cc1482`; explore=`f0a0d89a`; inspirations=`88afc093`, `a9afc4a3`

## Why this mutation
The previous RSI-style mechanism was a high-turnover style clone with poor predictive power. I replaced it with a volume-weighted VWAP-deviation factor that measures price pressure relative to the market-level liquidity, incorporating a 20-bar EMA to stabilize the signal and reduce churn, addressing the core issues of excessive turnover and lack of residual skill.

## Insights used
- [strategy_mutation][harmful][high]
- [new_mechanism][beneficial][high]
- [turnover_regularization][fragile][high]

## Concrete changes from the parent
1. **Replaced RSI-based price ratio with a VWAP-to-Close divergence mechanism normalized by volume.** — VWAP-to-close divergence captures intraday liquidity pressure and institutional flow imbalances, which is a structural anomaly less crowded than standard momentum. Normalizing by volume ensures that the signal is meaningful relative to the trading activity, reducing noise.
2. **Introduced a 20-bar EMA smoothing on the final ranking signal.** — The previous signal was too jittery for the T+1 execution lag. EMA smoothing stabilizes rank order, significantly reducing turnover and improving fitness in the face of the turnover regularizer.

