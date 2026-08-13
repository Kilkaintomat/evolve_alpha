# Factor `58656ad8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5cfcdc7e`; explore=`12430289`; inspirations=`29797602`, `4ab2ded5`

## Why this mutation
I am replacing the overly persistence-heavy EMA(15) with a faster EMA(5) to address the harmful rank autocorrelation and high turnover penalty. I am also substituting the static USDRUB macro-conditioning with a dynamic liquidity-volatility interaction by using VWAP-relative deviation scaled by the raw Parkinson range, capturing intraday liquidity shocks that were previously ignored.

## Insights used
- [turnover_optimization]
- [mechanism_design]
- [parameter_tuning]

## Concrete changes from the parent
1. **Reduced the EMA smoothing window from 15 to 5 bars.** — The previous 15-bar EMA resulted in an autocorrelation of 0.99, incurring a massive turnover penalty. A 5-bar window forces higher signal responsiveness and reduces persistence to manageable levels.
2. **Replaced static USDRUB macro-conditioning with a dynamic VWAP-relative price deviation signal.** — Static macro-conditioning (FX trend) was not providing enough cross-sectional alpha. Switching to VWAP-relative price pressure captures intraday liquidity imbalances, which are more indicative of short-term residual performance.
3. **Implemented non-linear scaling of Parkinson range volatility using a direct cross-sectional rank.** — Normalizing by the rank of Parkinson range volatility instead of EMA-smoothed values makes the risk-penalty more robust to regime shifts and avoids the lagging effect of time-series moving averages.

