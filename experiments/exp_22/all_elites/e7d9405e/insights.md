# Factor `e7d9405e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8d49ab97`; explore=`61d23862`; inspirations=`c1e1f625`, `12ee5c23`

## Why this mutation
This evolution stabilizes the fast-moving signal of the parent by introducing multi-scale smoothing via decay-linear windowing and replaces the volatile discrete boolean condition with a continuous-ranked measure. These changes directly address the high-turnover regularizer penalty and the poor martin_recency identified in the lineage.

## Insights used
- [turnover_regularization][harmful][high]
- [strategy_mutation][beneficial][medium]
- [policy_bias_optimization][fragile][high]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced the discrete boolean comparison (t1 < t2) with a ranked continuous differential measure.** — Boolean conditions create hard boundaries that lead to high churn when values hover near thresholds; a continuous ranking provides a stable gradient for the long-only book to follow, reducing unnecessary turnover.
2. **Introduced DECAYLINEAR smoothing on the final output to reduce signal noise and rank autocorrelation.** — High raw turnover (159.6) significantly penalizes net fitness. Smoothing the signal horizon helps match the strategy speed to the MOEX liquidity profile, lowering the annual gross turnover penalty.
3. **Normalized the delta-return component using cross-sectional ranking to prevent outliers from dominating the signal.** — Excessive sensitivity to individual stock outliers leads to impulsive rebalancing; cross-sectional normalization ensures that the signal expresses relative information consistently across the universe.

