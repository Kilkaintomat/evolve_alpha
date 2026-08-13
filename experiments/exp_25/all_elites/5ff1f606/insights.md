# Factor `5ff1f606` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8253c0c7`; explore=`9de92bd4`; inspirations=`baf48999`, `fcb9c4cf`

## Why this mutation
This evolution replaces simple price momentum with a microstructure-informed approach by combining abnormal volume and price-VWAP deviations. By normalizing the signal cross-sectionally and incorporating a longer-term trend alignment, we aim to reduce style correlation while lowering signal churn compared to the parent factors.

## Insights used
- mechanism_overshadowing
- turnover_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Introduced a liquidity-weighted price pressure signal using abnormal volume and VWAP-price divergence.** — Moving from raw price deltas to microstructure-based metrics like abnormal volume and VWAP divergence captures liquidity premiums and trader exhaustion, which are less crowded than standard price momentum.
2. **Applied ZSCORE normalization across the cross-section to standardize factor impact.** — ZSCORE reduces the influence of extreme price outliers in specific names, leading to a more stable weight distribution and lower turnover, directly addressing the high dispersion penalty observed in previous runs.

