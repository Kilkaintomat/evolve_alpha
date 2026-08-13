# Factor `53e4ac03` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4cb576fd`; explore=`6c934ec5`; inspirations=`5c9da624`, `05d678b1`

## Why this mutation
I am addressing the high signal autocorrelation and negative consistency (Martin_recency) by reducing the smoothing lag and introducing a volatility-weighted 'gap' feature to capture overnight information. This approach diversifies the alpha source while maintaining the proven residual momentum mechanism, with targeted lower windows to improve responsiveness to recent market regimes.

## Insights used
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Removed redundant signal smoothing and shortened volatility dampener window; specifically removed DECAYLINEAR(10) and shortened Parkinson window from 20d to 10d.** — High signal autocorrelation (0.941) suggests excessive lag; by removing the redundant DECAYLINEAR layer and accelerating the volatility dampener, the signal becomes more responsive to intraday/short-term price shifts and reduces MDD.
2. **Introduced an overnight gap signal (Open/Close ratio) to capture short-term microstructure reversals.** — The current mechanism relies solely on residual momentum and liquidity shocks; incorporating an overnight gap signal introduces an orthogonal source of alpha, helping to break style crowding and improve Martin_recency consistency.

