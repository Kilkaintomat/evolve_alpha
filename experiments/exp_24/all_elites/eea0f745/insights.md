# Factor `eea0f745` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f6b662a2`; explore=`29294563`; inspirations=`e40fdb86`, `5b2c6783`

## Why this mutation
This model blends the robust price-range normalization of Parent 1 with the exogenous macro-sensitivity identified as a key expansion area. By incorporating USDRUB dynamics and using a volatility-normalized range, we address the Martin ratio inconsistency and style correlation issues noted in the insights.

## Insights used
- [niche_diversification][beneficial][high]
- [mechanism_expansion][neutral][medium]
- [performance_bottleneck][fragile][high]

## Concrete changes from the parent
1. **Integrated macro-conditioned tilt by incorporating USDRUB daily returns into a price-range normalization formula.** — Incorporating exogenous context like USDRUB volatility helps distinguish stock-specific momentum from macro-driven systemic moves, lowering style correlation to pure price-momentum.
2. **Replaced fixed scalars with ZSCORE-based cross-sectional scaling to normalize the impact of different volatility regimes.** — Using ZSCORE instead of hard-coded multipliers improves robustness against shifts in market volatility and ensures the factor behaves consistently across different time periods.

