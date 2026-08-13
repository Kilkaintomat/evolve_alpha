# Factor `4b0b170b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b93973d2`; explore=`0b4d1f2d`; inspirations=`b8eb7054`, `69a9b5e1`

## Why this mutation
The current signal suffers from extreme turnover (287.9) due to short-term decay windows, leading to an excessive penalty. I have lengthened the momentum windows to 252 days and implemented a rank-based normalization (RANK) instead of ZSCORE to dampen outlier sensitivity, aiming to stabilize the signal and reduce churn while preserving the idiosyncratic alpha mechanism.

## Insights used
- Factor turnover is high (287.9) leading to a large regularizer (0.72). Current decay windows are too short, causing high signal churn and low RankIC stability. Increase decay windows significantly.
- The signal uses ZSCORE as the final output. Given the high turnover, consider using a rank-based normalization (RANK) to reduce the influence of outliers that are currently driving the high turnover.

## Concrete changes from the parent
1. **Lengthened time series signal decay windows to 126/252 days.** — Increasing the memory of the alpha signal reduces high-frequency noise and churn, lowering turnover while allowing for a more structural trend capture.
2. **Replaced ZSCORE with RANK for final cross-sectional normalization.** — RANK is more robust to extreme cross-sectional outliers than ZSCORE, which is crucial for reducing turnover and preventing the signal from being dominated by unstable, high-volatility names.

