# Factor `100d2bab` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f8083eb8`; explore=`53e2ed4b`; inspirations=`776b9f9d`, `19095e48`

## Why this mutation
I am introducing a multi-component alpha factor that balances structural microstructure signals (close-vwap pressure, amihud) with regime-adaptive momentum. By replacing the simple sum with ZSCORE-based cross-sectional normalization and increasing the smoothing window, I address the high signal turnover and IC decay identified in the lineage.

## Insights used
- [strategy_mutation][harmful][high]
- [threshold_tuning][fragile][medium]
- [matrix_reinitialization][fragile][medium]

## Concrete changes from the parent
1. **Increased signal smoothing from EMA(8) to EMA(40) and applied rank-based volatility scaling.** — Increasing the EMA window directly combats high signal turnover and IC decay observed in lineage; rank-based scaling prevents outliers in the volatility normalization from skewing the factor weights.
2. **Switched from a cumulative sum to a ZSCORE-normalized additive combination of microstructure and liquidity factors.** — ZSCORE normalization ensures that components like Amihud and pressure are comparable, preventing one anomalous metric from dominating the entire cross-section.

