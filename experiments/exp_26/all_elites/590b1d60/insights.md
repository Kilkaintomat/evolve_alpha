# Factor `590b1d60` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9b1cee47`; explore=`4f3dfe47`; inspirations=`51d455c9`, `54aa56bb`

## Why this mutation
I am introducing a macro-regime dependency by using the trend of Brent oil to modulate signal weights, addressing the lack of consistency across time blocks identified by poor martin_recency. I am also replacing linear signal summation with a rank-based ensemble to enforce distributional uniformity and improve cross-sectional stability.

## Insights used
- Factor turnover is high (187 annual), reducing fitness via regularizer (0.467). Strategy should increase smoothing (e.g., higher EMA windows) to lower signal_turnover_ann and improve net PnL.
- The negative martin_recency (-4.076) indicates inconsistent performance across recent blocks. Suggest introducing trend-quality filters like RSQUARE_T or volatility-weighting to favor more stable, persistent signals.
- Introduce a macro-regime dependency by multiplying the alpha by the sign of recent USDRUB or Brent trends to better align with the beta-neutral book's performance requirements.

## Concrete changes from the parent
1. **Introduced a regime-dependent signal multiplier using the slope of Brent crude oil prices.** — By scaling the alpha signal with the prevailing macro trend, we align the strategy with regime-specific returns, addressing inconsistency in performance across time blocks.
2. **Replaced additive ZSCORE signal synthesis with a rank-based ensemble approach.** — Using RANK instead of ZSCORE forces a uniform distribution across the 50-stock cross-section, mitigating extreme outlier sensitivity and improving consistency in the beta-neutral book's execution.
3. **Increased EMA smoothing window from 90 to 120 bars.** — Extending the smoothing window reduces high signal churn (turnover), directly addressing the regularizer penalty and improving the signal's persistence.

