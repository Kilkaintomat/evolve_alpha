# Factor `174630f9` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9de92bd4`; explore=`e4b30e2a`; inspirations=`8253c0c7`, `baf48999`

## Why this mutation
This model addresses the redundancy of momentum clones by shifting from simple price returns to a liquidity-aware microstructure signal. By incorporating a VWAP-to-Close deviation normalized by turnover, we capture short-term pressure while reducing the signal churn associated with pure momentum mechanisms.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced simple price-based momentum with a VWAP-to-Close deviation signal normalized by daily turnover ratio.** — Standard price momentum is highly crowded and style-redundant. VWAP-to-Close deviation captures microstructure liquidity pressure, providing a distinct, non-linear alpha component that is more adaptive than static price-window differences.
2. **Introduced cross-sectional ZSCORE normalization to stabilize rank-based signal distribution.** — Extreme values in raw signal inputs can distort portfolio weights. ZSCORE normalization improves cross-sectional stability across liquid names, directly addressing the dispersion penalty in the fitness function.

