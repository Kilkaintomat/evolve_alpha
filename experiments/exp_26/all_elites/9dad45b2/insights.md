# Factor `9dad45b2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ec73771f`; explore=`7f4bcf43`; inspirations=`48bf0958`, `3560185a`

## Why this mutation
I am replacing the high-churn 3-day EMA smoothing with a 20-day decay to stabilize the signal and reduce turnover costs, as suggested by the lineage. Simultaneously, I am introducing a relative-strength cross-sectional filter (using Rank(ret) over 252d) to better differentiate between regimes and improve the martin_recency score.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][fragile][high]
- [turnover_optimization][fragile][medium]

## Concrete changes from the parent
1. **Increased the smoothing window for the final signal ranking from 3-day EMA to 20-day DECAYLINEAR.** — High signal turnover (106) was heavily penalizing net performance; using a longer, linear decay window instead of a short EMA reduces churn while maintaining trend-following efficacy.
2. **Added a cross-sectional relative-momentum rank component.** — Incorporating the relative 252-day rank of returns helps distinguish between persistent outperforming assets and noisy reversals, directly addressing the poor martin_recency metric.

