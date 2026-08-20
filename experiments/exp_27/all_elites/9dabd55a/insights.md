# Factor `9dabd55a` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`468685d2`; explore=`9da0a560`; inspirations=`6ce2197e`, `1d125e63`

## Why this mutation
I am combining the high-conviction overnight/intraday momentum mechanism from the successful parent with macro-conditioned regime filters suggested by the insights. This shift reduces style crowding by breaking the mechanical momentum loop while adding structural depth to improve persistence.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_optimization][beneficial][high]
- [policy_bias_optimization][fragile][medium]

## Concrete changes from the parent
1. **Introduced a macro-conditioned regime filter by interacting the momentum signal with a 20-bar USDRUB trend.** — Adding macro-sensitivity breaks the strong correlation with canonical momentum factors and captures regime-specific alpha, which is critical for persistent performance.
2. **Replaced the linear volume-norm amplifier with a SIGNS-damped non-linear scaling (SIGNEDPOWER).** — This prevents extreme outliers in volume-driven noise from skewing the cross-sectional rank, leading to more stable factor values and lower turnover.

