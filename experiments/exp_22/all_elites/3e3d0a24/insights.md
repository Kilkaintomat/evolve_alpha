# Factor `3e3d0a24` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`87ae893c`; explore=`8b47d55f`; inspirations=`c13bf00c`, `17174cdf`

## Why this mutation
Increased signal agility by shortening EMA windows to reduce autocorrelation and turnover drag, while introducing a liquidity-weighted intraday reversal to capture microstructure inefficiencies. The integration of a non-linear volatility dampener replaces an overly aggressive term structure, improving overall risk-adjusted performance.

## Insights used
- Factor is overly stable (autocorr 0.994), incurring low turnover but missing fast-moving alpha. Reduce EMA smoothing windows (currently 20-60) to increase signal agility and improve RankICIR recency.
- The 'scale = 1.0 / (vol_term_struct + 1e-9)' component is intended to dampen high-vol, but the scaling is too aggressive, leading to unstable signal ranking. Replace with a milder log-based dampener.
- Intraday reversal (o-c) is only one component. Introduce overnight gap (c_prev - o) to capture separate microstructure effects, which are distinct from the current intraday pressure signal.

## Concrete changes from the parent
1. **Reduced smoothing windows from (20, 60) to (10, 30) for trend and volatility components.** — High autocorrelation (0.994) indicated the signal was too slow; shorter windows improve responsiveness to regime shifts without excessive noise increase.
2. **Replaced linear inverse volatility scaling (1/x) with a logarithmic dampener (1 / (1 + log(1 + vol_struct))).** — Original scaling was too punitive during market volatility spikes, leading to ranking instability; logarithmic decay provides a smoother, more robust dampener.
3. **Added an overnight gap component (c_prev - o) scaled by relative volume.** — Separating overnight information from intraday reversal captures distinct micro-structural frictions, diversifying alpha sources and reducing reliance on a single mechanism.

