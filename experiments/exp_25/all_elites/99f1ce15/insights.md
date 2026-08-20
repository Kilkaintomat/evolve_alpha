# Factor `99f1ce15` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`62aaa64c`; explore=`83a02c97`; inspirations=`28608178`, `c5c24008`

## Why this mutation
The current factor suffers from high turnover and weak predictive power. By replacing the ZSCORE normalization with a more robust RANK transformation and increasing the EMA smoothing window to 90 bars, we directly address the turnover regularizer penalty while improving signal stability.

## Insights used
- High factor_autocorr_raw (0.989) and signal_turnover_ann (25.7) suggest the factor is too slow, causing excessive turnover regularization. Introduce a faster mean-reverting term to improve responsiveness.
- ZSCORE output creates wide outliers, inflating position adjustments. Use RANK instead of ZSCORE to normalize cross-sectional inputs and reduce sensitivity to extreme daily price movements.
- turnover_optimization: High signal turnover (69.1) leads to a large regularizer (0.173), hurting fitness. The current 20-bar EMA is insufficient to dampen volatility. Increase EMA window to 60-120 to reduce churn.

## Concrete changes from the parent
1. **Replaced ZSCORE with RANK for cross-sectional normalization to mitigate outlier sensitivity.** — ZSCORE's reliance on mean and standard deviation makes the signal prone to noise from extreme price moves; RANK provides a bounded, uniform cross-sectional representation that inherently reduces turnover caused by outlier volatility.
2. **Increased EMA smoothing window from 20 to 90 bars to prioritize signal persistence.** — The previous smoothing window was insufficient to stabilize the signal, resulting in high churn and turnover costs. A 90-bar window aligns better with the 126-bar block assessment used for fitness calculation.

