# Factor `6fbba67a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ba05725f`; explore=`a7163fc5`; inspirations=`12c77f86`, `05fa2dc1`

## Why this mutation
This mutation targets the excessive turnover and high autocorrelation observed in the current high-fitness agent. By introducing a smoother, rank-based volume normalization and a volatility-contingent risk-capping mechanism, we stabilize the factor signals while retaining the multi-factor alpha structure that drives the high RankICIR.

## Insights used
- The factor has extremely high signal turnover (signal_turnover_ann=40.8) and high autocorr (0.972). Reducing the 20-day EMA or introducing a slower-decaying component would lower turnover costs and improve net fitness.
- Swap simple division by volume with a cross-sectional RANK of volume. Dividing by raw value creates extreme cross-sectional outliers that distort the RANK output. Ranking the flow signal components first will improve robustness.
- Martin_recency is notably negative (-4.751). The signal captures return but suffers from poor drawdowns. Incorporating a risk-adjusted weight, such as the ratio of return to rolling max drawdown, should improve tail-risk consistency.

## Concrete changes from the parent
1. **Replaced raw volume division with a RANK-normalized volume factor to mitigate outlier sensitivity.** — Raw volume measures fluctuate by orders of magnitude; using RANK limits the impact of extreme outliers and prevents specific liquid names from dominating the cross-sectional signal.
2. **Introduced a volatility-weighting mechanism using the ratio of signal to rolling max drawdown.** — This acts as a structural risk guard, reducing the influence of assets currently experiencing significant drawdowns, directly addressing the poor Martin recency metrics.
3. **Increased signal smoothing from 20-day EMA to 40-day exponential decay.** — Increasing the memory of the smoothing operator reduces signal churn (autocorrelation) and the associated turnover costs without sacrificing the core alpha components.

