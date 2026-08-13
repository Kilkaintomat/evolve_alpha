# Factor `29f48167` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`0df13fa1`; explore=`913a75a7`; inspirations=`413b2e9d`, `3fd93053`

## Why this mutation
I am introducing a dynamic regime-switching mechanism by modulating the liquidity-adjusted momentum with the market's recent trend deviation. This improves responsiveness while preserving the low-churn stability achieved by the 90-day EMA.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Integrated market regime modulation by scaling trend strength with the deviation of current market returns from their 60-day mean.** — This allows the factor to dampen momentum in range-bound market regimes and amplify it during directional trends, improving the signal's information content without increasing the turnover penalty.
2. **Replaced the linear RANK of the smoothed signal with a ZSCORE transform.** — ZSCORE preserves relative signal magnitude across the cross-section, ensuring that strong conviction signals are more aggressively weighted in the beta-neutral projection than with a uniform RANK.

