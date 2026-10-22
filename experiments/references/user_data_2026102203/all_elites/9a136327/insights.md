# Factor `9a136327` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fa4951a7`; explore=`b9eef6ee`; inspirations=`f3eb8cd3`, `0dd4596f`

## Why this mutation
To address high turnover and poor residual alignment, I replaced the short-term EWM with a longer DECAYLINEAR (30-day) window and normalized the gap using Parkinson range volatility. This combines liquidity-aware mean reversion with cost-efficient smoothing and better cross-sectional robustness.

## Insights used
- turnover_reduction
- volatility_scaling
- policy_bias_optimization

## Concrete changes from the parent
1. **Replaced the short-term EWM window (span=5) with a longer-term DECAYLINEAR decay (30-day) to reduce signal turnover and execution costs.** — High turnover metrics suggested the signal was too reactive. Smoothing over a longer horizon preserves the microstructure information while significantly reducing the regularizer penalty.
2. **Normalized the price-VWAP deviation using Parkinson range volatility (high/low) instead of simple standard deviation.** — Parkinson range volatility is a more efficient estimator of price discovery than return std, providing a better cross-sectional normalization that improves RankIC stability.
3. **Added a final cross-sectional ZSCORE after residualization to ensure the factor is properly centered, reducing magnitude outliers.** — Normalizing the signal cross-sectionally improves alignment with residual returns and helps the beta-neutral book (B2) extract more consistent alpha.

