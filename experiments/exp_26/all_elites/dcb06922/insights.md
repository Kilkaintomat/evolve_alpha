# Factor `dcb06922` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b15fd766`; explore=`487d579e`; inspirations=`3a45e369`, `970285e6`

## Why this mutation
This mutation targets the high-turnover/high-style-correlation problem by replacing the brittle VWAP/trend signal with a liquidity-aware microstructure mechanism. By introducing an Amihud-like price impact proxy and constraining it with a sigmoid-transformed turnover filter, we aim to improve signal quality and reduce turnover_reg while moving away from standardized momentum styles.

## Insights used
- strategy_mutation
- threshold_tuning
- policy_bias_optimization

## Concrete changes from the parent
1. **Replaced simple momentum with an interaction between price impact and liquidity regimes.** — Moving away from pure price trends toward liquidity-centric signals reduces correlation with standard momentum factors (style_max_corr) and captures the risk premium associated with trading frictions.
2. **Introduced a smooth sigmoid mapping for volume-based liquidity filtering instead of binary thresholds.** — Binary thresholds create discontinuities in the factor ranking that generate noise; smooth sigmoid functions allow for continuous and robust weighting of liquidity across the cross-section.
3. **Increased EMA window for smoothing to reduce signal churning.** — High signal turnover (turnover_reg) is a major drag on net fitness; smoothing the composite signal allows for a better information horizon while maintaining lower trading costs.

