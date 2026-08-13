# Factor `cab8e5c2` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`be08b9aa`; explore=`17461277`; inspirations=`9c560247`, `2b6cfe2b`

## Why this mutation
This mutation preserves the high-performing beta-neutral momentum and microstructure components while introducing a regime-switching mechanism conditional on Brent oil trends. By scaling signal components dynamically with respect to volatility regimes, we expect to improve the consistency of returns (improving Martin ratio) and reduce the reliance on a single market phase.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_design][fragile][high]
- [parameter_tuning][rigid][medium]

## Concrete changes from the parent
1. **Introduced a regime-switching conditioning factor based on Brent crude oil price trends.** — Incorporating exogenous macro context like Brent trends allows the factor to dynamically adjust positions during different energy-driven market regimes, potentially reducing drawdown and improving sign consistency.
2. **Replaced static signal weights with a dynamic weighting mechanism using inverse volatility scaling.** — Static weights are prone to parameter sensitivity; scaling by inverse volatility ensures that the most stable/less noisy components contribute more to the final signal, especially during high-volatility periods.

