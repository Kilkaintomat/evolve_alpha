# Factor `8b47d55f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ad3e213d`; explore=`d0c8082d`; inspirations=`62f79f00`, `81b0bf6e`

## Why this mutation
Used Parent 2 as a baseline to optimize the lottery penalty and trend persistence while addressing the high turnover bottleneck. Introduced a more robust volatility-scaling mechanism and multi-day gap EMA to improve information horizon and signal quality, directly targeting the identified performance bottlenecks.

## Insights used
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][fragile][high]

## Concrete changes from the parent
1. **Replaced single-day overnight gap with a 5-day EMA of gaps, scaled by relative volume.** — Moving to a multi-day EMA smooths out idiosyncratic overnight noise, providing a more persistent signal of momentum drift and reducing excess churn in the ranking.
2. **Increased lottery_penalty window from 5 to 20 days and adjusted its weight.** — A 5-day window was too reactive; 20 days better captures sustained lottery-seeking behavior, allowing for a more stable and meaningful penalty on speculative junk names.
3. **Modified volatility term structure scaling to be inverse-squared.** — The previous linear inverse dampening failed to penalize extreme regimes sufficiently. Squaring the term structure denominator (or its root) creates a stronger, non-linear regime filter that better protects the book from high-volatility tail events.

