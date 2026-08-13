# Factor `ecab24dd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`154f88b9`; explore=`a4016a68`; inspirations=`9dd4cdee`, `7fa1676c`

## Why this mutation
I integrated a volume-weighted price trend mechanism to differentiate from pure momentum, while using decay-weighted smoothing to optimize the churn-responsiveness trade-off identified in the lineage. By introducing a Brent-trend macro-conditioning term to the momentum slope, the factor captures regime-dependent performance, effectively reducing the correlation with the canonical momentum style.

## Insights used
- strategy_mutation [harmful] [high]
- mechanism_expansion [beneficial] [high]
- strategy_mutation [fragile] [medium]

## Concrete changes from the parent
1. **Replaced simple price slope with a volume-weighted trend and macro-conditioned multiplier.** — Adding volume weighting helps differentiate the trend signal from pure price-momentum clones, high-scoring style_max_corr, and the macro-multiplier introduces regime-dependent alpha to improve diversification.
2. **Implemented DECAYLINEAR smoothing on the final output to control churn.** — The previous turnover was excessively high (35.0); applying a 40-day decay-weighted filter stabilizes the factor path, lowering the turnover regularizer while retaining predictive momentum.

