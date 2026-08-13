# Factor `51d455c9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1cd8c57a`; explore=`a969e3e9`; inspirations=`f2c5f967`, `96373d54`

## Why this mutation
I am preserving the robust price pressure/VWAP divergence mechanism from Parent 1 while introducing an overnight gap decomposition and structural volatility scaling to address the performance inconsistencies and turnover inefficiencies identified in the insights. By replacing the static Parkinson scaling and smoothing with more adaptive components, I expect to improve signal quality and consistency across various market regimes.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [policy_bias_optimization]

## Concrete changes from the parent
1. **Incorporated an overnight gap signal (Open / Close_lag) combined with intraday microstructure divergence (Close / VWAP) to isolate overnight sentiment from daily noise.** — This addresses the lack of overnight/intraday decomposition, providing a more granular signal that differentiates transient daily price fluctuations from consistent informational drift.
2. **Implemented adaptive volatility scaling using the inverse of a 60-day range volatility proxy instead of a simple 20-day Parkinson window.** — This reduces sensitivity to noise and structural shocks, directly mitigating the inconsistent performance (Martin ratio) observed in the lineage.
3. **Introduced a aggressive rank-clip (Winsorization) on the raw signal before EMA smoothing to address tail instability.** — Winsorizing extreme outliers stabilizes the ranking process, reducing the jittery signal extremes that contribute to high signal turnover without adding alpha.

