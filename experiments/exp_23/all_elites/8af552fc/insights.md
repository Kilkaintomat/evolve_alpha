# Factor `8af552fc` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`154f88b9`; explore=`a4016a68`; inspirations=`9dd4cdee`, `9c95a0e5`

## Why this mutation
This mutation pivots away from raw price momentum by introducing a volume-weighted microstructure signal combined with macro-conditioning. By using the relationship between volume-weighted average prices and closing prices filtered by oil price trends, the mechanism becomes structurally distinct from existing momentum clones and addresses the high style correlation.

## Insights used
- Factor autocorrelation is 0.95, indicating very slow turnover which limits responsiveness. Reduce the 12-bar window in SLOPE_T to increase sensitivity to recent price action and improve rank_ic.
- Introduce a macro-conditioned tilt by multiplying the SLOPE_T result with the trend of 'brent' or 'usdrub', capturing regime-dependent cross-sectional performance not tied to pure momentum.
- Incorporate 'vwap' or 'turnover' to capture microstructure liquidity anomalies, which are currently underexplored and can lower style_max_corr.

## Concrete changes from the parent
1. **Implemented a volume-weighted price deviation measure using VWAP and Close, combined with a macro-regime tilt from BRENT price trends.** — This diversifies the factor away from pure price momentum by capturing liquidity-based microstructure anomalies and market-regime dependencies, aiming to lower the style correlation.
2. **Reduced the smoothing window from 12 bars to 5 bars and applied DECAYLINEAR for signal stability.** — Shortening the window increases responsiveness to fast-moving microstructure signals, while DECAYLINEAR prevents the excessive churn that plagued the original SLOPE_T implementation.

