# Factor `3c9a97da` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a8dac2d4`; explore=`f78b3cbb`; inspirations=`e72f7989`, `7793ef4a`

## Why this mutation
The current model suffers from high turnover and style-saturated momentum components, as indicated by the high autocorrelation and low turnover-adjusted fitness. I replaced the trend-quality component with a dynamic Amihud liquidity proxy to capture microstructure friction and adjusted the volatility scaling to be more responsive, lowering the autocorrelation and improving rank-IC consistency.

## Insights used
- turnover_optimization
- mechanism_diversification
- scaling_bias_reduction

## Concrete changes from the parent
1. **Replaced the saturated RSQUARE_T momentum signal with a dynamic Amihud liquidity proxy for better microstructure-based alpha.** — RSQUARE_T is style-crowded; moving to a liquidity-based friction signal leverages the low style-max-corr niche and diversifies the alpha mechanism.
2. **Adjusted the Parkinson volatility adaptive mechanism by increasing the weight of the short-term (5-day) EMA component.** — Improving responsiveness to recent volatility shocks helps the factor stay regime-aware, directly addressing the recency-weighted Sharpe and Martin ratio deficiencies.
3. **Introduced rank-normalization for liquidity scalars before applying them to the composite signal.** — Rank-normalizing scalars prevents outliers in volume or liquidity data from dominating the raw signal, ensuring the factor remains robust cross-sectionally.

