# Factor `55d2d0fd` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`59f63c06`; explore=`7a0e14d5`; inspirations=`9e3f0d53`, `8e5c9d38`

## Why this mutation
I am combining the high-performance IMAX mechanism from Parent 1 with the liquidity-validation insights from Parent 2 to create a more robust, regime-aware signal. By incorporating relative volume and volatility scaling, I address the low signal decay and high drawdown issues observed in the parents.

## Insights used
- [strategy_mutation][beneficial][high]
- [new_mechanism][beneficial][high]
- [strategy_mutation][fragile][medium]

## Concrete changes from the parent
1. **Integrated volatility and liquidity scaling into the high-recency signal logic.** — Scaling the breakout signal by inverse volatility and relative volume centers the weight on high-conviction, regime-appropriate moves, reducing the sensitivity to noise that plagued the original IMAX signal.
2. **Reduced the lookback window for the high-recency operator.** — Shortening the window from 60 to 30 bars aligns the factor with the observed 40-bar information decay horizon, improving the responsiveness of the alpha.
3. **Added EMA smoothing to the final signal.** — Applying a light EMA smoothing reduces daily rank churn, which historically penalizes fitness via the turnover regularizer.

