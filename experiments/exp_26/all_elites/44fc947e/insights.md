# Factor `44fc947e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b46e361e`; explore=`dbc83b7d`; inspirations=`09d8d118`, `91c42bbc`

## Why this mutation
I am introducing an adaptive liquidity-volume interplay mechanism while preserving the successful 40-day momentum and 5-day reversal structure. This balances trend-following benefits with microstructure-based reversal, addressing the high turnover and recency inconsistencies identified in the lineage.

## Insights used
- turnover_optimization
- mechanism_mutation
- strategy_mutation

## Concrete changes from the parent
1. **Implemented a volume-price interplay signal using the correlation between daily returns and value-turnover.** — High-volume price moves often indicate conviction, while price reversals on abnormal volume suggest liquidity exhaustion. This adds a structural mechanism distinct from momentum, helping to lower style_max_corr.
2. **Replaced the simple 5-day reversal sum with a decay-weighted sum (DECAYLINEAR) and added adaptive ICIR-based weighting for signal synthesis.** — DECAYLINEAR improves the alignment of the reversal component with market decay dynamics, making it more robust. Weighting components by their historical stability (ICIR-proxy) reduces churn compared to equal ZSCORE weighting.

