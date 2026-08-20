# Factor `d5ae43bd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`78aed7bd`; explore=`5b919342`; inspirations=`372753ca`, `218e119e`

## Why this mutation
The current model uses an EMA(20) which is too noisy, and the signal components lack proper interaction. By implementing SIGNEDPOWER to multiply flow and microstructure pressure, we capture convergent alpha states, and by introducing a Parkinson range normalization, we prevent high-volatility regimes from overwhelming the signal.

## Insights used
- feature_engineering
- strategy_mutation
- policy_bias_optimization

## Concrete changes from the parent
1. **Implemented a non-linear interaction between institutional flow and microstructure pressure using SIGNEDPOWER, followed by ZSCORE normalization.** — Multiplicative interaction isolates regimes where both flow and pressure agree on price direction, while ZSCORE ensures consistent feature scaling for the rank-based alpha construction.
2. **Replaced simple Parkinson-based damping with a relative range normalization: (close - vwap) / (high - low + 1e-9).** — Normalizing pressure by realized daily volatility (high-low) provides a more robust microstructure signal that adapts to regime-specific volatility, reducing signal sensitivity to noise.

