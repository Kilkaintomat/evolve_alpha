# Factor `e0803dd8` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d9f9c6ef`; explore=`f2cc12a9`; inspirations=`9b364f3d`, `a95cbf3b`

## Why this mutation
I am combining the high-fitness trend momentum from Parent 1 with the institutional microstructure signals (VWAP deviation) found in Parent 2, while adding a continuous signal-to-noise ratio to replace hard binary filters. This approach targets the identified turnover bottlenecks and Martin recency issues by smoothing signal entry and reinforcing the residual trend component.

## Insights used
- turnover_reduction
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced hard binary 'abs_mom' filter with a continuous sigmoid-like scaling mechanism.** — Binary filters create sharp ranking discontinuities that increase turnover and trigger frequent entry/exit. A continuous scaling approach allows the model to tilt toward higher-conviction trends without discarding contrarian signals.
2. **Integrated an Amihud liquidity-divergence component with a 252-day lookback.** — Expanding the mechanism to include tail-risk liquidity shocks helps to diversify away from pure momentum and captures risk premia not represented in the residual trend.

