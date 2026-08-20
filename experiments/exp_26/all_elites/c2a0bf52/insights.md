# Factor `c2a0bf52` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`08f2b4f5`; explore=`ac284af0`; inspirations=`7ddba2c7`, `ea8b93df`

## Why this mutation
I am integrating a dynamic liquidity-beta mechanism into the existing alpha signal structure to address liquidity-based risk premia while utilizing a more granular 5-day EMA to improve signal responsiveness. By replacing rigid global gates with adaptive relative volume and volatility scaling, the program should better navigate various market regimes without excessive turnover.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Introduced a liquidity-beta component to compute the sensitivity of individual asset turnover to market-wide liquidity shocks.** — Incorporating liquidity sensitivity allows the factor to avoid assets sensitive to market-wide liquidity dry-ups, which improves the beta-neutral book's stability and sharpe ratio.
2. **Refined smoothing by reducing the EMA window to 5 days, complemented by an adaptive relative volume multiplier.** — Shortening the EMA window improves IC decay horizon and responsiveness, while the relative volume multiplier ensures that high-conviction events are prioritized, balancing responsiveness against the high churn observed in earlier iterations.

