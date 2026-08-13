# Factor `c95ea8a4` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`29294563`; explore=`3f287cd1`; inspirations=`fadc2323`, `1f41df17`

## Why this mutation
This evolution combines liquidity-based microstructure anomalies with macro-conditioned regime tilts to break style correlation with standard momentum. By introducing a decay-based smoothing and volatility normalization, we aim to improve recency-weighted RankICIR while reducing signal turnover.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_optimization][fragile][medium]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity impact proxy and scaled it by Parkinson volatility to create a microstructure-sensitive signal.** — This replaces complex price-volume interactions with a more direct measure of structural market friction, which is robust to regime shifts and improves signal quality.
2. **Added a continuous USDRUB macro-regime tilt using a scaled trend signal.** — Incorporating exogenous context allows the factor to adapt to FX-driven volatility waves in the MOEX, reducing style correlation and boosting residual alpha.
3. **Applied DECAYLINEAR (60) for signal smoothing to replace rigid hardcoded scalars.** — This reduces signal noise and turnover, directly addressing the high turnover penalty while improving factor autocorrelation.

