# Factor `2f1fa9f0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f82bf971`; explore=`7a138a45`; inspirations=`3f82ccbd`, `82c9b3ff`

## Why this mutation
The current signal has high turnover and negative RankIC, suggesting both over-reactivity and incorrect orientation. I am flipping the signal to align with the residual return direction and increasing the smoothing window to 60 days to reduce turnover drag and filter out intraday noise, while introducing a liquidity-volatility filter to improve signal stability.

## Insights used
- Current signal has high turnover (101.0) and fast decay (1.5 bars). Mutation should replace DECAYLINEAR(10) with a 22-60 bar range to slow signal churn and reduce regularizer drag.
- Current signal (close-vwap) is essentially mean-reversion, but RankIC is negative (-0.0047). The factor is consistently capturing the wrong direction. Flip the signal sign to test if it improves RankIC.
- Factor autocorrelation is 0.846 with high turnover (74.2). The current 20-day EMA is too reactive. Increase EMA span to 60-120 days to reduce noise and lower trading costs.

## Concrete changes from the parent
1. **Increased signal smoothing duration and inverted signal polarity.** — By shifting from a 20-day EMA to a 60-day EMA, we reduce the impact of high-frequency noise and lower turnover, which lowers the turnover regularizer penalty. Inverting the signal addresses the observed negative RankIC by aligning the factor's mean-reversion logic with the empirical direction of residual return residuals.
2. **Implemented cross-sectional Z-score normalization for the microstructure signal.** — Z-score normalization ensures that the factor values are comparable across securities regardless of their absolute price levels, preventing outliers from dominating the cross-sectional ranking and enhancing the stability of the signal.

