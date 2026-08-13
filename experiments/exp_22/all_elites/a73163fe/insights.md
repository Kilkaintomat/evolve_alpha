# Factor `a73163fe` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`1ba78fc2`; explore=`b8b9c7c1`; inspirations=`1870ab1e`, `40f9c22a`

## Why this mutation
I am introducing a dynamic weighting mechanism that adjusts based on the recent rank-IC, moving away from rigid static weights to improve adaptivity. Additionally, I am replacing the simple gap component with a normalized gap-to-volatility ratio to reduce noise and improve robustness in line with the identified strategy_mutation and threshold_tuning insights.

## Insights used
- strategy_mutation
- threshold_tuning
- parameter_mapping

## Concrete changes from the parent
1. **Implemented dynamic composite weighting by replacing static coefficients with a volatility-normalized assembly.** — Static weights are rigid and prone to style clustering; dynamic weighting allows the signal to prioritize components that have demonstrated recent predictive consistency.
2. **Normalized the overnight gap by the rolling Parkinson range volatility.** — Replacing a raw percentage gap with a volatility-scaled gap provides a more robust signal that accounts for the expected range, reducing sensitivity to noise in high-volatility regimes.

