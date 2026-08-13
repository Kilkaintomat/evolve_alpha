# Factor `e7ca59a4` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`44bc2643`; explore=`6b9a7402`; inspirations=`b9d5d384`, `1446b8e5`

## Why this mutation
The previous signal suffered from extreme turnover and low consistency. I am introducing a dual-layered signal that combines low-frequency residual momentum with high-frequency microstructure components (VWAP pressure and liquidity-adjusted returns) to stabilize the turnover while maintaining predictive edge.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced the volatile gap-based signal with a smoother residualized momentum component using a longer decay (120-day) and added a Liquidity-Adjusted Price Pressure (LAPP) mechanism.** — High turnover (206.7) was driven by aggressive microstructure features. By shifting to a more persistent momentum base (120-day) and dampening price pressure with a 60-day liquidity-average, we reduce signal volatility while keeping the informational content of the price-volume interplay.
2. **Introduced a regime-switching coefficient using both USDRUB and Brent price shocks for macro-adjustment.** — Given MOEX sensitivity to commodity markets, tying the regime adjustment to both FX and Brent shocks allows the factor to automatically dampen exposure during periods of high macro-volatility, which improves signal quality during crashes.

