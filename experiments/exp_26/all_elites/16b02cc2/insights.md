# Factor `16b02cc2` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`7fa2f275`; explore=`0a562f67`; inspirations=`39c17fc3`, `6b335e01`

## Why this mutation
Combining momentum with microstructure-based pressure and currency regime conditioning to improve signal quality beyond simple price movements. The strategy uses microstructure-informed volume-price interaction and ZSCORE to ensure robust, rankable signals that reduce reliance on style-correlated momentum clones.

## Insights used
- [mechanism_mutation][beneficial][high]
- [turnover_reduction][beneficial][medium]
- [performance_tuning][fragile][medium]

## Concrete changes from the parent
1. **Integrated an intraday microstructure component by scaling returns with relative volume and VWAP-price divergence.** — Microstructure signals provide independent alpha from pure momentum. By measuring the divergence between close and VWAP, we capture intraday pressure, reducing correlation with existing momentum-style factors.
2. **Replaced raw sum mechanisms with EMA-smoothed, ZSCORE-normalized cross-sectional outputs.** — ZSCORE normalization ensures the cross-sectional ranking is stable across different volatility regimes, while EMA smoothing reduces reliance on noisy daily changes, improving signal decay characteristics.

