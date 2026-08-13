# Factor `c34ea3cc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d934d2dc`; explore=`f5cc5e9f`; inspirations=`1701fb4e`, `b1ac8588`

## Why this mutation
The factor currently suffers from high turnover and style crowding due to excessive reliance on momentum and microstructure noise. I introduced a trend-following regime filter on market volatility to gate signal strength and replaced the high-turnover Amihud shock with a stable ZSCORE-based cross-sectional filter to reduce churn.

## Insights used
- [strategy_mutation][harmful][high]: High signal_turnover_ann (162.1) significantly penalizes fitness.
- [style_diversification][fragile][medium]: The style_max_corr (0.839) is high, suggesting the factor is a momentum/reversal hybrid clone.
- [strategy_mutation][beneficial][medium]: Amihud_shock division is high-impact. Replace with a ZSCORE/RANK transformation to prevent extreme value outliers from dominating the cross-section.

## Concrete changes from the parent
1. **Introduced a market-volatility regime filter to gate signal strength; specifically replaced the raw signal with itself multiplied by the inverse of a 60-day rolling market volatility trend.** — High volatility regimes often break momentum signals; gating exposure based on market volatility improves risk-adjusted returns and reduces drawdowns during unstable periods.
2. **Replaced the noisy Amihud shock with a cross-sectional ZSCORE to stabilize signal outliers; specifically swapped the multiplicative amihud_shock denominator for a RANK-based normalization.** — Extreme microstructure outliers created unnecessary signal churn; ZSCORE/RANK normalization enforces cross-sectional consistency and reduces the impact of volatile liquidity shocks.
3. **Increased the lead-lag REGBETA window from 20 to 60 days.** — A longer window produces a more stable estimator of cross-sectional sensitivity to market moves, improving the signal-to-noise ratio and reducing high-frequency jitter.

