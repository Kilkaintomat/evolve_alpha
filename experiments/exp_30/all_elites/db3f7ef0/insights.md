# Factor `db3f7ef0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`472761d5`; explore=`b65b2140`; inspirations=`d0adbe5d`, `fb52ac52`

## Why this mutation
I am replacing the high-churn quantile-based signal with a more robust, liquidity-weighted idiosyncratic distance-to-support measure. This structural change targets the high turnover and style correlation identified in the lineage, while incorporating volatility normalization to improve risk-adjusted returns.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [new_mechanism]

## Concrete changes from the parent
1. **Replaced the raw quantile-based price ratio with a volume-normalized idiosyncratic distance-to-support signal.** — The original quantile signal had high turnover and sensitivity to noise. By using an idiosyncratic distance-to-support (idiosyncratic price relative to a longer 60-bar rolling minimum) scaled by relative volume, the signal becomes both more stable and fundamentally anchored to liquidity dynamics.
2. **Increased signal decay horizon and applied volatility normalization.** — Extending the decay to 60 bars directly addresses the turnover penalty (signal_turnover_ann) by reducing rebalancing frequency. Parkinson volatility scaling suppresses signal intensity during high-noise, high-volatility regimes, leading to a more consistent RankIC.

