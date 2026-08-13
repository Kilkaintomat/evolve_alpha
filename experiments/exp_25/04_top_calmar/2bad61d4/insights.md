# Factor `2bad61d4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7b4423d1`; explore=`547c4334`; inspirations=`8253c0c7`, `5057e72c`

## Why this mutation
I am replacing the noisy multiplicative interaction and the sluggish 60-day EMA regime filter with a cross-sectional liquidity-beta sensitivity and a faster-decaying microstructure anomaly. This addresses the high turnover and weak RankIC observed in the parents while maintaining the successful EMA smoothing structure by decoupling the gap signal decay from the rank-stabilization window.

## Insights used
- strategy_mutation: Current mechanism relies on beta_lead (CORR(ret, shift(mkt, 1), 60)). Introduce a new mechanism focusing on volume-weighted divergence (e.g., VWAP relative to close) to capture microstructure frictions.
- policy_bias_optimization: The additive combination of beta_lead and gap_trend (ZSCORE) assumes linear interaction. Given the low RankIC, replace with a non-linear ranking fusion or rank-based multiplication to avoid outlier distortion.
- strategy_mutation: The gap_trend (EMA 5) is effectively a short-term reversal signal that conflicts with the 40-day smoothing. Decouple these time horizons by using a faster decay for the gap signal.

## Concrete changes from the parent
1. **Replaced the USDRUB regime filter with a cross-sectional liquidity-beta signal (CORR of return to turnover).** — USDRUB trends were shown to have low predictive power for individual stock residuals. A liquidity-beta measure captures institutional execution pressure, which is more directly relevant to individual stock performance.
2. **Decoupled signal components by using a faster decay for microstructure-gaps and a slower one for ranking stabilization.** — The 40-bar smoothing was masking the short-term gap dynamics. Decoupling allows us to capture fast-moving microstructure information while keeping the final rank stable enough for low turnover.

