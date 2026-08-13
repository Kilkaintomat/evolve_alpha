# Factor `580224ba` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0e39c4f6`; explore=`6cd84bd7`; inspirations=`76236a91`, `92e952aa`

## Why this mutation
The current strategy suffers from excessive turnover and inconsistency due to high-frequency signals. I am introducing a macro-regime filter (USDRUB) and lengthening smoothing windows to stabilize performance and reduce cost, while keeping the microstructure-based Corwin-Schultz spread mechanism which provides strong alpha.

## Insights used
- High signal turnover (261.1) and low autocorr (0.188) indicate excessive churn. Increase smoothing windows (e.g., EMA from 30 to 60-120) to reduce costs and improve net fitness.
- The negative martin_recency (-3.826) suggests inconsistent performance across time regimes. Introduce a macro-regime filter (e.g., USDRUB or RUONIA trend) to deactivate the signal during unfavorable market regimes.
- Replace the simple 20-day volatility scaling (TS_STD) with a longer-term risk measure (e.g., 60-day) to prevent the alpha from being dominated by transient volatility spikes.

## Concrete changes from the parent
1. **Increased signal smoothing and risk windowing; specifically expanded EMA window to 60 days and volatility scaling window to 60 days.** — Longer windows filter out transient noise and reduce high-frequency churn, directly addressing the excessive turnover and low signal autocorrelation observed in the current generation.
2. **Introduced a macro-regime filter based on USDRUB trend; specifically, a dampening multiplier 1.0 - RANK(abs(usdrub_trend)).** — Systematic market regimes (FX volatility) often degrade the alpha of microstructure signals. This filter suppresses signal strength during periods of high macro instability to improve consistency.

