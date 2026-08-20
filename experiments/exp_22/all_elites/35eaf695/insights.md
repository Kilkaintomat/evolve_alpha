# Factor `35eaf695` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d0e6430b`; explore=`2dcd247e`; inspirations=`4adcf804`, `c685422c`

## Why this mutation
This factor improves upon the volatility-normalized price deviation mechanism by injecting a microstructure-informed volume weight and a smoother decay profile. By replacing static scaling with volume-conditioned dynamics, we aim to reduce style correlation while simultaneously improving the signal-to-noise ratio and lowering turnover-induced costs.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Introduced a volume-weighted normalization and replaced simple mean with a linear decay function.** — High churn in the parent (100.4 turnover) necessitates a smoother signal. Moving from static TS_MEAN to DECAYLINEAR(20) provides a more robust, persistent trend signal. Incorporating relative volume weights the signal by liquidity intensity, capturing microstructure-driven anomalous behavior.

