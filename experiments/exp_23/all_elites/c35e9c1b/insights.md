# Factor `c35e9c1b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`511177cb`; explore=`82b0e68f`; inspirations=`7d7e9a87`, `70c673df`

## Why this mutation
I am combining the microstructure-friction mechanism with improved sensitivity to recent regime shifts by reducing the smoothing window and adding a log-transformed volume-price trend component. This addresses the high autocorrelation and poor recency performance while maintaining the structural integrity of the microstructure anomaly.

## Insights used
- Factor is too stable (autocorr 0.999), causing it to miss recent alpha regime shifts. Reduce DECAYLINEAR window from 60 to 20-30 to increase turnover and responsiveness to recent price shocks.
- Amihud proxy uses absolute returns which can spike excessively. Replace ret.abs() with a rank-based version or log-scaling to mitigate outliers and stabilize the cross-sectional signal.
- Integrate a volume-price trend component, like CORR(ret, volume), to capture divergence between liquidity flow and price action.

## Concrete changes from the parent
1. **Reduced smoothing window and replaced raw absolute return scaling with rank-based normalization to improve signal sensitivity and robustness.** — Reducing the DECAYLINEAR window from 60 to 25 allows the factor to adapt faster to changing market regimes. Using RANK instead of raw absolute returns for Amihud eliminates outlier sensitivity that previously caused unstable signals.
2. **Incorporated a volume-price trend component (CORR(ret, volume)) multiplied into the final factor to capture liquidity-flow divergence.** — Integrating CORR(ret, volume) adds a directional liquidity signal that complements the volatility/illiquidity anomaly, providing a nuanced alpha source that is less style-correlated than pure microstructure ratios.

