# Factor `1d30d57f` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`a3f841dd`; explore=`5d37ba9d`; inspirations=`41b3d73e`, `671ad0fc`

## Why this mutation
The signal turnover is currently excessive due to a 5-bar decay window and high-noise components. I am increasing the smoothing window to 15 to dampen noise and utilizing a rank-based Amihud proxy to improve cross-sectional stability, aiming to directly reduce the turnover_reg penalty.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (129.8) aggressively erodes fitness via the 0.0025 multiplier.
- [threshold_tuning][rigid][medium]: The 5-bar DECAYLINEAR smoothing is insufficient for the current high signal volatility.
- [factor_refinement][beneficial][low]: VWAP pressure uses (vwap-c)/c, which is sensitive to price levels. Use ZSCORE(RANK((vwap-c)/vwap)) to ensure scale-invariance.

## Concrete changes from the parent
1. **Increased signal smoothing depth and transitioned to rank-based normalization for price-level sensitive components.** — Increasing the DECAYLINEAR window from 5 to 15 bars reduces signal churn by filtering high-frequency noise. Using RANK on vwap_pressure ensures that the signal is scale-invariant, preventing price-level outliers from disproportionately dominating the cross-section.

