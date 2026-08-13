# Factor `b110c6fa` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c29e2241`; explore=`694d2b7c`; inspirations=`db959d79`, `fe8da9dc`

## Why this mutation
I am integrating a Corwin-Schultz spread proxy to capture microstructure liquidity premiums, addressing the high signal turnover while maintaining the robust Parkinson-volatility scaling. I've increased the REGBETA window to 250 bars for regime stability and added a DECAYLINEAR trend-weighting mechanism to prioritize recent cross-sectional information, directly addressing the recency and fitness-stability gaps.

## Insights used
- [strategy_mutation][beneficial][medium]: Add a microstructure-informed feature like the Corwin-Schultz spread proxy
- [parameter_tuning][rigid][medium]: The beta estimation window (120) is shorter than the 250-bar standard
- [strategy_mutation][beneficial][low]: The current signal lacks a trend-decay element. Incorporate a DECAYLINEAR

## Concrete changes from the parent
1. **Integrated a Corwin-Schultz spread proxy (based on high/low ratios) as a liquidity-premium feature.** — Microstructure spreads are persistent indicators of liquidity risk; incorporating this relative to standard log-turnover adds a new, uncorrelated alpha component that helps diversify the mechanism away from pure momentum.
2. **Increased REGBETA and trend lookback windows to 250 bars to improve regime stability.** — Standardizing the beta window to 250 bars aligns the model with stable market regimes, reducing noise in residual returns that previously contributed to poor IC consistency.
3. **Applied DECAYLINEAR weighting to the composite signal to prioritize recent information.** — Decay-weighting improves the information horizon by ensuring that the most recent price-volume dynamics have a higher weight in the final ranking, directly addressing the poor recency-weighted Martin ratio.

