# Factor `090f184b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5da4b2fc`; explore=`82c0bb36`; inspirations=`b5e442a2`, `f3b40d0f`

## Why this mutation
I am introducing a macro-conditioned flow signal that incorporates USDRUB trends to reduce market correlation and improve signal richness, while tightening the turnover mechanism by using a non-linear decay transition to mitigate the high turnover identified in lineage. This strategy aims to improve the Martin ratio by stabilizing the long-short book against regime-dependent macro shocks.

## Insights used
- The signal is too slow (autocorr 0.97, ic_decay 40). EMA(60) and 60-bar windows excessively smooth the signal, causing high turnover penalties. Reduce window sizes to 10-20 bars for better responsiveness.
- Factor autocorrelation is 0.981 and signal_turnover_ann is 35.6, exceeding the 10x target. The DECAYLINEAR(20) is too slow. Mutate to shorter windows or use impulsive operators like SIGN(DELTA) to reduce turnover.
- Add a measure of volume-price divergence (e.g., VWAP vs close price) to capture liquidity pressure, which is currently underexplored compared to basic volume/price correlation.

## Concrete changes from the parent
1. **Introduced a macro-conditioning gate for the flow signal by interacting volume-price correlation with the signed trend of USDRUB.** — By conditioning the flow-price mechanism on a macro variable (USDRUB), we introduce a non-canonical alpha source that reduces style correlation with momentum, helping the factor survive regime shifts.
2. **Shortened the signal processing windows from 60-bar aggregates to 15-bar windows and replaced fixed EMA smoothing with a faster, decay-based response.** — Decreasing the window size increases signal responsiveness and reduces the IC decay horizon, which directly addresses the high turnover and sluggishness noted in the lineage while keeping the rank autocorrelation manageable.

