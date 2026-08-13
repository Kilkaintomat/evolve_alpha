# Factor `6e5e3a56` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e2d7764f`; explore=`39d632d2`; inspirations=`d9e84b37`, `d5ae43bd`

## Why this mutation
The signal suffers from high churn and potential overfitting to microstructure noise. By orthogonalizing the key components (gap, pressure, flow) and replacing volatile scaling with a more stable, floor-regulated regime measure, we improve signal independence and robustness.

## Insights used
- [strategy_mutation][beneficial][high]
- [microstructure_refinement][beneficial][medium]
- [threshold_tuning][fragile][low]

## Concrete changes from the parent
1. **Orthogonalized signal components using ZSCORE normalization before composite construction.** — Orthogonalization ensures that the microstructure pressure, flow, and overnight gap contribute independently to the alpha, preventing one component from dominating and reducing style-correlation noise.
2. **Replaced the volatile Parkinson-based denominator with a more stable, floor-regulated volatility measure.** — The original denominator (vol_regime + 1e-9) was prone to explosion during low-volatility periods; introducing a floor-regulated measure ensures consistent signal scaling throughout different market regimes.
3. **Introduced an asymmetric volume-weighting to the VWAP pressure term.** — Institutional impact is typically more pronounced during high volume. Weighting the pressure component by the sign of volume-relative-to-trend captures this asymmetry better than a symmetric ratio.

