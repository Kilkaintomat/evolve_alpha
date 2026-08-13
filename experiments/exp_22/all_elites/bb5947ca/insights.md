# Factor `bb5947ca` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ed89bdaa`; explore=`37ddcecd`; inspirations=`c9c913b3`, `3826fa10`

## Why this mutation
This evolution stabilizes the signal by extending the DECAYLINEAR window to reduce turnover and introduces a long-term trend component to anchor performance stability, addressing the negative martin_recency score. By replacing the noisy EMA-based Parkinson scaler with a more stable long-term TS_MEAN, we reduce signal volatility while maintaining the microstructure-informed alpha.

## Insights used
- turnover_optimization
- performance_bottleneck
- mechanism_tuning

## Concrete changes from the parent
1. **Increased signal smoothing horizon by extending the DECAYLINEAR window from 25 to 60 bars.** — High autocorrelation and turnover regularizer costs indicated excessive signal sensitivity; this change forces longer-term alpha persistence, directly improving the fitness regularizer.
2. **Integrated a 252-day return trend component for long-term stability.** — Recent performance instability (negative martin_recency) was addressed by anchoring the signal with a structural trend component, diversifying the alpha beyond purely short-term microstructure.
3. **Swapped EMA-based Parkinson volatility scalar for a 60-bar TS_MEAN.** — EMA was found to be overly sensitive to noise; a simple rolling mean provides more stable scaling, reducing signal noise and improving the consistency of the cross-sectional ranking.

