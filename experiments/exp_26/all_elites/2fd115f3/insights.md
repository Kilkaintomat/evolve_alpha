# Factor `2fd115f3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f4858cd6`; explore=`5631406f`; inspirations=`ab78e288`, `83d9febe`

## Why this mutation
This mutation stabilizes the high-turnover microstructure signal by replacing the raw addition factor with a regime-conditioned, liquidity-aware structure. By incorporating Brent-beta alignment and abnormal volume, we address the harmful high-turnover artifact while leveraging the beneficial structural mechanism of oil-sensitivity.

## Insights used
- The Brent-beta mechanism (REGBETA(ret, brent, 60)) lacks directional sign. Multiply by the trend of Brent prices to create a regime-aware directional tilt instead of a purely volatility-based one.
- Current residual IC is very low (0.0025). The factor lacks macro-conditioning. Introduce interaction terms with USDRUB or Brent trends to capture regime-specific alpha.
- The use of (vol_damp + 1e-6) is a basic stabilizer. Replace with a more robust scaling using TS_RANK or quantile-based normalization to mitigate extreme outliers in volatility.

## Concrete changes from the parent
1. **Implemented a regime-aware macro-tilt by multiplying the microstructure signal with the rolling 60-day Brent return trend.** — This corrects the lack of directional conditioning noted in the Brent-beta mechanism. It ensures that the alpha factor aligns with structural market regimes, potentially increasing the rank IC.
2. **Replaced simple division by volatility with a robust TS_RANK scaling for the volatility-dampening component.** — Standard return-based volatility scaling can be skewed by outliers. TS_RANK provides a distribution-agnostic normalization that ensures signal stability across the cross-section.
3. **Added an abnormal volume interaction term using the ratio of volume to its own 60-day average.** — Abnormal volume acts as a proxy for conviction. This helps filter for higher-quality signals, reducing noise from low-conviction periods and improving signal-to-noise ratio.

