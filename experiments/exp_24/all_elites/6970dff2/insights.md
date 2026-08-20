# Factor `6970dff2` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`0e482e67`; explore=`8bf6a7c6`; inspirations=`202d22cd`, `3368fac7`

## Why this mutation
The signal turnover is currently excessive (212.3), heavily penalizing fitness. I am extending the DECAYLINEAR smoothing window to 252 bars to drastically reduce turnover and improve signal stability, while integrating a volatility-scaling mechanism (EMA-based Parkinson) to improve risk-adjusted returns and drawdown consistency.

## Insights used
- The signal_turnover_ann is high (212), penalizing fitness by 0.531. Increasing the DECAYLINEAR window from 90 bars to 180-252 bars will lower turnover and improve the rank autocorrelation, enhancing net fitness.
- The range volatility scaling using a 20-bar mean is noisy. Replacing the rolling mean with an EMA(20) will provide smoother volatility normalization, reducing factor jitter and improving the RankIC stability.
- Incorporating a trend quality measure like RSQUARE_T of past returns into the ranking logic can prioritize stable trends over volatile ones.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 90 to 252 bars.** — This change drastically reduces signal churn (turnover), which is the primary bottleneck for fitness in this specific iteration.
2. **Replaced rolling mean in range volatility normalization with an EMA(20).** — EMA provides a smoother response to volatility changes, reducing the noise in the scaling factor and improving the RankIC stability.
3. **Added an RSQUARE_T trend quality filter to the ranking logic.** — Prioritizing stocks with consistent, stable trends over those with volatile, erratic returns improves the Martin ratio and drawdown consistency.

