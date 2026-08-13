# Factor `67dcd87e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3368fac7`; explore=`8bf6a7c6`; inspirations=`202d22cd`, `0e482e67`

## Why this mutation
The current signal suffers from excessive turnover (212.3) and poor churn management. I am implementing a significantly longer DECAYLINEAR window (252 bars) to enforce stability and a trend-quality filter using RSQUARE_T to prioritize consistent price paths, addressing both the turnover penalty and the low martin_recency.

## Insights used
- The signal_turnover_ann is high (212), penalizing fitness by 0.531. Increasing the DECAYLINEAR window from 90 bars to 180-252 bars will lower turnover and improve the rank autocorrelation, enhancing net fitness.
- Incorporating a trend quality measure like RSQUARE_T of past returns into the ranking logic can prioritize stable trends over volatile ones.

## Concrete changes from the parent
1. **Extended the signal smoothing horizon from 90 to 252 bars using DECAYLINEAR.** — Extending the window reduces daily rank churn and lowers the turnover regularizer penalty, which is currently the primary drag on fitness.
2. **Integrated a trend-quality scalar based on RSQUARE_T(c, 20) as a multiplier to the alpha.** — Weighting the signal by the R-squared of the trend ensures that only stocks with consistent, non-random price paths receive high ranks, improving the return-to-drawdown consistency (martin_recency).

