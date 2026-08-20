# Factor `18e012c7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a95cbf3b`; explore=`5a6a1033`; inspirations=`9b364f3d`, `bb63e9c3`

## Why this mutation
Acting on the [turnover_optimization] and [strategy_mutation] insights, this mutation replaces the high-turnover 21-day reversal with a more robust decay-weighted momentum signal. To further address the [policy_bias_optimization] insight, it replaces the binary USDRUB macro sign with a Z-scored trend measure, allowing for more nuanced exposure modulation.

## Insights used
- turnover_optimization
- strategy_mutation
- policy_bias_optimization

## Concrete changes from the parent
1. **Replaced high-turnover 21-day reversal with a 60-day decay-weighted momentum signal to reduce signal churn.** — High turnover metrics (~103%) indicate excessive sensitivity to daily noise; moving to a longer, decay-weighted window stabilizes rank autocorrelation and improves the turnover-adjusted fitness.
2. **Introduced Z-scored USDRUB trend modulation using a rolling window instead of a simple binary sign.** — Binary regime flags often cause abrupt signal shifts at thresholds; continuous Z-scoring allows for smoother, more adaptive weighting of market exposure relative to currency performance.

