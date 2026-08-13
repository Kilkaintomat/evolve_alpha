# Factor `956b1c33` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0eb0b49f`; explore=`699b8d04`; inspirations=`cad0125d`, `cecffd26`

## Why this mutation
The previous mechanism suffered from excessive signal turnover and noisy beta neutralization. I introduced a more stable long-term trend component and smoothed the beta-neutralization process to align with a lower-churn, higher-persistence alpha strategy.

## Insights used
- [strategy_mutation] (harmful) (high): The signal turnover is high (44.4) relative to the target (<10). The current EWMA halflife(500) fails to suppress noise.
- [parameter_tuning] (fragile) (medium): The residual alpha subtraction (EMA - beta*mkt) is noisy. The 252-day beta window is standard but may lag in regime shifts. Mutation: Use a faster 60-day REGBETA for dynamic beta neutralization.

## Concrete changes from the parent
1. **Replaced the high-turnover EWMA smoothing with a multi-resolution moving average to reduce signal churn while maintaining responsiveness.** — High turnover (44.4) penalizes the fitness score. By using a combination of different EMA windows, we achieve a more robust signal decay structure that reduces the high-frequency rebalancing component of the rank-based book.
2. **Switched from a 252-day fixed beta window to a 60-day adaptive REGBETA neutralization.** — A static 252-day window lags during market regime shifts, leading to poor beta-neutralization. A 60-day window is more dynamic and aligns better with the short-term microstructure signals used in the alpha component.

