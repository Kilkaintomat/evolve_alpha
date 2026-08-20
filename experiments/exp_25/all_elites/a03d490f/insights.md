# Factor `a03d490f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`98ee55d0`; explore=`c01f37c0`; inspirations=`fbc06123`, `4eecc7f6`

## Why this mutation
I am introducing a multi-component alpha that combines the lead-lag residual momentum with a turnover-weighted microstructure pressure and a dividend-yield intensity measure to diversify away from style-crowded momentum. The decay window is reduced to 12 bars to resolve the underperformance in responsiveness identified in the parents.

## Insights used
- Factor is overly slow (autocorr 0.989), leading to high signal-turnover penalties. Reduce DECAYLINEAR window from 30 to 10-15 bars to increase responsiveness while maintaining long-term stability.
- Incorporate a dividend-yield intensity measure (e.g., div_yield relative to sector/median) to diversify the signal away from the 0.751 style correlation.
- The microstructure component (TS_CORR(res_ret, vol, 20)) captures price-volume divergence. Add a Parkinson range volatility (high/low) factor to better isolate microstructure frictions in low-liquidity MOEX stocks.

## Concrete changes from the parent
1. **Reduced the smoothing decay window from 30 to 12 bars and implemented a multi-factor blend.** — Increasing responsiveness addresses the high signal-turnover penalty (autocorrelation of 0.989) while 12 bars provides enough stability for the T+1 execution lag.
2. **Added dividend-yield intensity and Parkinson range volatility factors.** — These additions diversify the alpha sources beyond standard residual momentum, helping to break the high style correlation with canonical factors.

