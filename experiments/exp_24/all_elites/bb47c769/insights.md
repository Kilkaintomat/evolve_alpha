# Factor `bb47c769` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`199b06df`; explore=`62849368`; inspirations=`2313b27b`, `ccf2ccdc`

## Why this mutation
The new mechanism moves away from pure momentum by incorporating volume-conditioned microstructure divergence and macro-regime adaptation. By combining VWAP-residual price pressure with Brent-trend scaling, the factor reduces style crowding from canonical RSI-momentum variants while improving drawdown consistency.

## Insights used
- [style_diversification][harmful][high]
- [strategy_mutation][beneficial][high]
- [strategy_innovation][neutral][medium]

## Concrete changes from the parent
1. **Integrated microstructure divergence (close vs VWAP) normalized by volume-to-turnover ratios.** — Moving from price-only momentum to microstructure-based pressure signals captures institutional order flow exhaustion, providing a differentiated edge from common RSI variants.
2. **Scaled the signal by a macro-conditioned multiplier using smoothed Brent crude oil trends.** — Integrating Brent returns as a conditioning factor adapts the strategy to the Russian market's sensitivity to energy exports, improving regime-specific performance and consistency.
3. **Implemented a rank-transform applied to decay-linear smoothed signals for cross-sectional stability.** — Decay-linear weighting prioritizes recent information while the rank transformation stabilizes signal intensity, reducing turnover-driven penalties.

