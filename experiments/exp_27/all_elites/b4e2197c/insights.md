# Factor `b4e2197c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`646b3b32`; explore=`15127cf0`; inspirations=`e7482ed0`, `1f5e5aa4`

## Why this mutation
This mutation addresses the high-turnover/short-horizon failure mode identified in both parents by replacing daily deltas with a 20-bar decay-weighted moving average of price-volume dynamics. By incorporating volume-price correlation (institutional flow) and normalizing via cross-sectional ZSCORE, we transform the brittle, high-churn signals into a smoother, lower-turnover alpha factor.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_mutation][harmful][high]
- [volatility_scaling][fragile][medium]

## Concrete changes from the parent
1. **Replaced short-term price deltas with decay-weighted moving averages of volume-weighted price residuals.** — Short-term delta signals produce high signal noise and turnover. Substituting with decay-weighted averages (20-bar) increases the information horizon and improves signal stability, directly reducing the turnover regularizer penalty.
2. **Implemented cross-sectional ZSCORE normalization across the signal generation chain.** — Raw returns or ratios often contain scale distortions across stocks. ZSCORE normalization ensures the cross-sectional distribution is balanced, which improves the beta-neutral book's ability to maintain a strictly zero-net market exposure.

