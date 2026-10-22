# Factor `71d4c36c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`b9eef6ee`; explore=`0dd4596f`; inspirations=`f3eb8cd3`, `f5d1a408`

## Why this mutation
The parent's high signal turnover is penalized heavily. I am introducing a longer DECAYLINEAR window (25 days) to reduce turnover and stabilize rankings, while normalizing the pressure factor by the Parkinson range-volatility to prioritize price discovery efficiency, addressing the 'signal_refinement' and 'strategy_mutation' insights.

## Insights used
- The signal turnover (143.6) is excessively high, resulting in a 0.359 penalty that halves the fitness_core. Increase the DECAYLINEAR window from 5 to 20-40 to stabilize ranks and reduce trading costs.
- Replace simple VWAP-deviation with a Parkinson range-volatility-normalized gap ( (close/vwap-1) / (high/low) ) to weight signals by price discovery efficiency.

## Concrete changes from the parent
1. **Implemented volatility-normalized microstructure pressure by scaling the VWAP-gap with the Parkinson range (high/low ratio).** — Normalizing by price range ensures that microstructure imbalances are evaluated relative to the stock's own volatility, preventing high-volatility noise from dominating the ranking.
2. **Increased signal smoothing window to 25 days using DECAYLINEAR to reduce signal turnover.** — Expanding the decay window significantly reduces the annual gross turnover of the long-only book, directly mitigating the 0.0025x turnover penalty while maintaining a directional bias.

