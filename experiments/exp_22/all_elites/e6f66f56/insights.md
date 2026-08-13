# Factor `e6f66f56` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b83df515`; explore=`4070d689`; inspirations=`118ecb48`, `96df6d05`

## Why this mutation
To improve mechanism diversity and Martin recency, I integrated overnight gap behavior and replaced the static EMA smoothing with a volatility-aware decay mechanism. This hybridizes the existing microstructure-momentum strategy with new path-quality and overnight-anomaly insights to reduce style correlation and improve performance consistency.

## Insights used
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][medium]
- [policy_bias_optimization][fragile][high]

## Concrete changes from the parent
1. **Incorporated overnight price gap (Close_t-1 to Open_t) into the return signal to capture idiosyncratic gap behavior.** — Overnight returns often contain information orthogonal to daytime momentum; adding this helps diversify the alpha sources and reduces reliance on daytime-only price dynamics.
2. **Replaced static EMA(20) smoothing with a volatility-weighted decay (DECAYLINEAR) for final signal processing.** — Static smoothing fails during high-volatility regimes where information decays faster; adaptive decay allows the factor to remain stable in low-vol and responsive in high-vol environments.

