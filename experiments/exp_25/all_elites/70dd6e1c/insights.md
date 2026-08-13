# Factor `70dd6e1c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9b71c39e`; explore=`0bd4c3e5`; inspirations=`b35d0c0c`, `7d4f9eaa`

## Why this mutation
The model addresses the excessive turnover and low signal conviction identified in the parent programs. By extending the decay window to 120 bars, we stabilize the factor, while introducing a non-linear SIGNEDPOWER transformation and ZSCORE scaling improves individual name conviction and outlier discrimination.

## Insights used
- Factor turnover is excessive (228.2 annual). Current decay of 60 bars is insufficient for signal stability. Increase decay windows (DECAYLINEAR) to 120+ to reduce churn and preserve turnover regularizer budget.
- The factor relies on raw rankings of gaps and vwap deviations. Introduce non-linear scaling (e.g., SIGNEDPOWER) or cross-sectional quantile clipping to lower volatility in the final signal ranks.
- RankICIR (0.148) is low relative to t-stat (6.97). The mechanism lacks conviction on individual names. Consider ZSCORE normalization instead of RANK to amplify outlier signal strength, improving spread in expected returns.

## Concrete changes from the parent
1. **Increased decay duration and introduced non-linear signal amplification.** — Extending the DECAYLINEAR window to 120 bars significantly reduces turnover regularizer penalties, while SIGNEDPOWER(..., 2.0) applied to the gap component amplifies high-conviction overnight signals, improving the information-to-noise ratio.
2. **Switched final signal normalization from RANK to ZSCORE.** — ZSCORE preserves the cross-sectional dispersion in expected returns, which typically enhances RankICIR when the underlying signal has genuine predictive power compared to the flat RANK transformation.

