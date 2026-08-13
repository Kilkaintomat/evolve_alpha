# Factor `21272ff2` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`58dba733`; explore=`ee19acfc`; inspirations=`19fc8e7b`, `5fc6066c`

## Why this mutation
Replaced the redundant volume-moving-average mechanism with a price-volume interplay strategy utilizing Corwin-Schultz spread proxy and residualized Parkinson volatility to capture liquidity-based anomalies. This structural change targets the high style correlation and low information efficiency identified in the parent.

## Insights used
- mechanism_redundancy
- strategy_mutation

## Concrete changes from the parent
1. **Implemented Corwin-Schultz spread proxy as a liquidity-based anomaly indicator; calculated as a function of daily high/low price ratios over a rolling window.** — High/low price ratios capture microstructure frictions and volatility-adjusted liquidity, which are distinct from pure volume signals and help reduce style correlation with canonical momentum/volume factors.
2. **Incorporated residualized Parkinson volatility by removing market-beta-related noise.** — Residualization isolates idiosyncratic volatility, which is a stronger predictor of future performance than total realized volatility, as it focuses on stock-specific risks.
3. **Transitioned from unnormalized time-series aggregation to cross-sectional ZSCORE normalization.** — Cross-sectional normalization ensures the signal is invariant to changes in participant distribution over time, improving the robustness of the ranking across diverse market regimes.

