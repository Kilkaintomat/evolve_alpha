# Factor `5dd53a7c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`921a1e7b`; explore=`6ec6ba8e`; inspirations=`82651b54`, `e601c2ed`

## Why this mutation
The signal turnover is currently too high due to fast decay, leading to excessive turnover costs. I increased the decay windows to 60/120 to reduce churn and applied a ZSCORE normalization to the Corwin-Schultz spread to prevent volatility outliers from dominating, which should enhance signal stability.

## Insights used
- [turnover_optimization][beneficial][high]
- [threshold_tuning][rigid][medium]

## Concrete changes from the parent
1. **Increased the DECAYLINEAR windows from (40, 90) to (60, 120) to reduce signal churn.** — Higher decay horizons reduce the sensitivity of the final rank to high-frequency noise, effectively lowering the gross signal turnover and associated transaction costs while maintaining the structural alpha signal.
2. **Applied cross-sectional ZSCORE normalization to the Corwin-Schultz spread component.** — Raw spreads can have extreme values due to illiquidity or price gaps; normalizing them across the cross-section ensures that the signal scale is consistent and prevents individual stocks from distorting the alpha ranking.

