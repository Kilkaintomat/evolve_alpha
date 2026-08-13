# Factor `3b410bf1` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9f790892`; explore=`c021bc42`; inspirations=`d6dca84c`, `2ab1da82`

## Why this mutation
I am introducing a macro-conditioned tilt by calculating the correlation of residuals with Brent crude oil, which is highly relevant for the MOEX energy-heavy index. I am also increasing the smoothing window to 60 days to stabilize the signal and reduce turnover, addressing the identified high turnover and poor RankIC stability.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_optimization][fragile][medium]
- [mechanism_exploration][beneficial][medium]

## Concrete changes from the parent
1. **Incorporated macro-conditioned signal by calculating the rolling correlation of beta-neutral residuals with Brent crude returns.** — This targets the MOEX-specific energy dependency, improving Martin recency by aligning the signal with the primary macro driver of the market.
2. **Increased signal smoothing from 10/20 bars to 60 bars using DECAYLINEAR.** — This stabilizes the factor and reduces high-frequency turnover, directly improving fitness by lowering the turnover-regularizer penalty.

