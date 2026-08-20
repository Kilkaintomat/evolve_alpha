# Factor `d91f489e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a5e18336`; explore=`b304dd98`; inspirations=`8c375afa`, `481f8e50`

## Why this mutation
The current signal has excessive autocorrelation and poor responsiveness to microstructure shifts. By replacing static correlations with a cross-sectional lead-lag macro interaction and introducing an overnight-vs-intraday spread, we create a more dynamic mechanism that better exploits microstructure frictions.

## Insights used
- [strategy_mutation][harmful][high]: The signal has extreme autocorrelation (0.997) and zero informational decay (horizon 1.0), indicating it is effectively static. Mutation should shorten lookback windows to increase responsiveness and signal churn.
- [policy_bias_optimization][harmful][high]: RankIC is near-zero (-0.0015). The current mechanism (flow + liquidity shock) is not capturing predictive residual performance. Swap the flow/shock composite for a cross-sectional lead-lag macro interaction.
- [strategy_mutation][beneficial][high]: Add an intraday vs overnight component (e.g., open-to-close vs close-to-open returns). This exploits microstructure frictions not currently captured by daily volume/price correlations.

## Concrete changes from the parent
1. **Replaced static price-volume correlation with a cross-sectional lead-lag interaction modulated by market returns.** — The previous flow proxy was too static and failed to capture predictive residual performance; interacting with lagged market returns allows the signal to catch regime-dependent lead-lag relationships.
2. **Introduced an intraday vs overnight return spread to capture microstructure frictions.** — Intraday pressure often differs from overnight gap behavior; combining these provides an informational advantage that daily aggregates miss, helping to lower the decay horizon.

