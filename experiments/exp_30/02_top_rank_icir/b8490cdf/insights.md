# Factor `b8490cdf` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`38a9a6fb`; explore=`aca1bf4b`; inspirations=`3b15289a`, `328fe90e`

## Why this mutation
The factor suffers from excessive signal turnover and persistence, likely due to a 60-bar decay window and unstable interaction terms. By replacing the product interaction with a rank-based additive combination and shortening the decay window to 20 bars, we directly address the high-turnover/high-autocorrelation issues while maintaining structural integrity.

## Insights used
- [strategy_mutation][harmful][high]: The signal incorporates a 60-bar mean of residual returns, which creates extreme persistence (factor_autocorr_raw=0.970). This causes high turnover costs that erode fitness. Shift to faster, lower-autocorrelation momentum mechanisms.
- [strategy_mutation][harmful][high]: Current signal decay (DECAYLINEAR(60)) is too slow given the high signal turnover (214.7). Shorten the decay window to 5-10 bars to better match the intraday alpha decay horizon.
- [matrix_reinitialization][fragile][medium]: The combined_signal product interaction is unstable. Using division or additive rank-based combination might improve cross-sectional ordering robustness and reduce the impact of outliers in the liq_cost term.

## Concrete changes from the parent
1. **Replaced product-based signal combination with rank-based additive logic; specifically, transformed reversal and residual components to ZSCORES before summing them.** — Product interactions are hyper-sensitive to outliers in either term, leading to unstable signal values. Adding ZSCORES ensures both components contribute proportionally to the final ranking, increasing robustness.
2. **Reduced the DECAYLINEAR smoothing window from 60 to 20 bars.** — A 60-bar window induced excessive signal persistence (autocorrelation 0.97), leading to high turnover penalties. A 20-bar window allows the factor to capture intraday and short-term microstructure shifts more responsively.

