# Factor `c1e6987e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3328e2e6`; explore=`0f5c5a79`; inspirations=`62a17803`, `f34ac6b2`

## Why this mutation
I am introducing a volatility-adjustment mechanism by dividing the alpha by rolling Parkinson volatility to mitigate high-volatility regimes and reducing the smoothing window to improve the signal's responsiveness to microstructure anomalies. This addresses the high style correlation and excessive smoothing identified in the recent lineage while preserving the core microstructure logic of the parent.

## Insights used
- [strategy_mutation][rigid][high]
- [threshold_tuning][fragile][medium]
- [matrix_reinitialization][rigid][medium]

## Concrete changes from the parent
1. **Integrated a rolling Parkinson range volatility adjustment to the alpha signal.** — High volatility regimes skew the cross-sectional ranking; normalizing the alpha by 20-day high-low range volatility (Parkinson) makes the signal more robust to periods of structural instability.
2. **Reduced the DECAYLINEAR smoothing window from 180 to 40 bars.** — A 180-bar window acts as an extreme bottleneck for information flow; reducing this to 40 bars aligns the smoothing with the observed 40-bar information decay horizon, leading to more responsive rankings.
3. **Removed the overnight gap component.** — Historical performance of the gap signal was negative in the current additive synthesis; removing it simplifies the mechanism and focuses the signal on the proven price-VWAP and abnormal volume components.

