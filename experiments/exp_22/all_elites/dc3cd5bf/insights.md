# Factor `dc3cd5bf` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`06d3619c`; explore=`3031e11b`; inspirations=`8c3a7f3d`, `22a1711b`

## Why this mutation
The current alpha successfully captures lead-lag and microstructure but suffers from high turnover and noise. I am introducing a volatility-of-volatility penalty and a rank-based liquidity adjustment to stabilize the factor and improve risk-adjusted performance without sacrificing the microstructure-informed signal.

## Insights used
- [turnover_optimization][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [signal_refinement][fragile][medium]

## Concrete changes from the parent
1. **Increased DECAYLINEAR smoothing window to 65 days and introduced a volatility-of-volatility penalty.** — Expanding the decay window reduces churn, while the volatility-of-volatility (TS_STD of TS_STD) penalizes unstable price ranges to improve the Martin ratio and risk-adjusted return.
2. **Replaced direct turnover divider with a rank-based liquidity adjustment.** — Using RANK(turnover) instead of raw turnover prevents outliers from dominating the signal and ensures more consistent cross-sectional weight distribution.

