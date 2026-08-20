# Factor `a53577e8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`90d0f314`; explore=`e788db0b`; inspirations=`cf3d1828`, `0150167a`

## Why this mutation
I integrated a liquidity-aware turnover normalization and a macro-tilt conditioned on USDRUB trends to reduce the strategy's reliance on pure market beta. This synthesis preserves the proven momentum core while addressing the high turnover and directional bias highlighted by the program insights.

## Insights used
- policy_bias_optimization
- strategy_mutation
- policy_optimization

## Concrete changes from the parent
1. **Replaced absolute volume with turnover ratio (volume / shares_outstanding) as the liquidity proxy for cross-sectional normalization.** — Absolute volume biases the ranking toward large-cap stocks; turnover ratio provides a more robust, scale-independent measure of liquidity that improves cross-sectional stability.
2. **Integrated a macro-conditioning gate using the 20-day trend of USDRUB.** — The original factor was directional beta-heavy; multiplying the momentum signal by the USDRUB trend adapts the factor to different volatility and FX regimes, improving the recency-weighted Martin ratio.
3. **Shortened the DECAYLINEAR smoothing window to 12 bars.** — High factor autocorrelation (0.959) suggests potential for lower churn; reducing the decay window captures faster signal turnover without increasing costs, aligning with signal decay horizons.

