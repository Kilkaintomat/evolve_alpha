# Factor `6db6b86c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b965ddc5`; explore=`8bf6a7c6`; inspirations=`202d22cd`, `3368fac7`

## Why this mutation
Increased the smoothing decay window to stabilize signal turnover and mitigate excessive regularizer costs while introducing an overnight gap component to capture neglected information diffusion. These changes address the high turnover identified in lineage and improve the structural basis of the alpha factor.

## Insights used
- strategy_mutation: The signal_turnover_ann is high (212), penalizing fitness by 0.531. Increasing the DECAYLINEAR window from 90 bars to 180-252 bars will lower turnover and improve the rank autocorrelation, enhancing net fitness.
- strategy_mutation: The range_sig uses (h+l)/2 difference. Add an overnight gap component (open - prev_close) to capture overnight information diffusion, which is often neglected in current price-volume focused signals.

## Concrete changes from the parent
1. **Extended DECAYLINEAR smoothing window from 90 to 252 bars to reduce signal churn.** — High signal turnover was identified as a primary drag on fitness (0.531 regularizer penalty). Increasing the smoothing window forces the signal to prioritize persistent trends over high-frequency noise, which improves the rank autocorrelation and stabilizes the long-only book.
2. **Incorporated an overnight gap component (open / prev_close - 1) into the raw momentum signal.** — Integrating overnight returns captures information diffusion that occurs outside regular trading hours, providing a source of alpha that is less correlated with intraday VWAP-relative signals and reducing style-max-corr.

