# Factor `54a33da6` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`202d22cd`; explore=`0d6ac053`; inspirations=`bf364aff`, `61c9ee8e`

## Why this mutation
I am combining the liquidity-adjustment mechanism of the parent with an improved signal-processing pipeline. By implementing a non-linear volatility dampener and a longer smoothing window, I aim to reduce signal turnover while maintaining responsiveness to idiosyncratic residuals.

## Insights used
- strategy_mutation
- logic_refinement
- mechanism_expansion

## Concrete changes from the parent
1. **Extended the EMA smoothing window to 120 bars to reduce signal churn.** — Increasing the smoothing window significantly reduces signal turnover and turnover-related penalties, which historically improves the rank_icir_recency by stabilizing the long-only book participation.
2. **Replaced the 252-day Parkinson decile-gate with a 60-day rolling ZSCORE-based volatility dampener.** — A faster rolling window allows the factor to adapt to localized volatility regimes more effectively than a fixed 252-day gate, leading to better drawdown management.
3. **Incorporated a cross-sectional Amihud measure (return / impact * turnover).** — Standardizing liquidity impact across the cross-section helps identify assets where the price is moving with lower volume-cost, improving the quality of the idiosyncratic signal.

