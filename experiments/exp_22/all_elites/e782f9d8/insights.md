# Factor `e782f9d8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4c274e5f`; explore=`1606eedb`; inspirations=`09e4f087`, `65738401`

## Why this mutation
Reduced smoothing and adjusted macro-regime scaling to improve signal responsiveness, directly addressing high autocorrelation and low IC identified in the insights. Integrated a volume-weighted microstructure component to enhance cross-sectional discrimination.

## Insights used
- strategy_mutation
- parameter_tuning
- policy_bias_optimization

## Concrete changes from the parent
1. **Reduced smoothing window and adjusted non-linear scaling for signal stabilization.** — Shortened the final DECAYLINEAR smoothing window to increase sensitivity to new information, and lowered the SIGNEDPOWER exponent to preserve cross-sectional signal nuance.
2. **Introduced a volume-weighted microstructure metric (volume-weighted price pressure).** — Adding a (close - vwap) / vwap component captures short-term microstructure pressure, which provides an orthogonal signal to residual momentum when liquidity is tight.
3. **Modified macro-regime tanh sensitivity.** — Reduced the scaling factor within the tanh function to prevent binary clipping of the USDRUB trend, allowing for a more granular regime-tilt.

