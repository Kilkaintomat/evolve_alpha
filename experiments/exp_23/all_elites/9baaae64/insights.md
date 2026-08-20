# Factor `9baaae64` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0b4d1f2d`; explore=`59495848`; inspirations=`e46f4fbc`, `e1feb7f0`

## Why this mutation
This mutation targets the excessive turnover and stagnant ranking (autocorr 0.988) by replacing the slow 40-bar EMA with a more responsive decay mechanism and introducing a cross-sectional lead-lag factor. By incorporating a volatility-gated microstructure component alongside a yield-based condition, the factor gains structural depth and improved responsiveness to market regimes.

## Insights used
- Factor turnover is high (287.9) leading to a large regularizer (0.72). Current decay windows are too short, causing high signal churn and low RankIC stability. Increase decay windows significantly.
- Introduce a cross-sectional lead-lag mechanism using the correlation of individual stock returns with lagged market returns, as the current residual momentum is overly crowded and generates low net PnL.
- Integrate 'value minus growth' or 'dividend-yield' cross-sectional factors as a conditioning mechanism for the momentum signal to improve the poor Martin ratio (-3.383).

## Concrete changes from the parent
1. **Replaced the slow 40-bar EMA smoothing with a faster 12-bar DECAYLINEAR to improve signal responsiveness while maintaining controlled turnover.** — Existing high autocorrelation indicated the signal was too stagnant; reducing the smoothing window improves information decay capture and reduces the turnover penalty.
2. **Added a dividend-yield cross-sectional conditioning factor and a lead-lag residual correlation component to the alpha composite.** — These additions diversify the strategy away from crowded momentum signals and introduce behavioral factors that improve the risk-adjusted return (Martin ratio).
3. **Replaced the rigid FX volatility gate with a non-linear, squashed regime-scaling function.** — Prevents extreme market values from distorting cross-sectional ranks, improving the overall stability and coverage of the factor across different regimes.

