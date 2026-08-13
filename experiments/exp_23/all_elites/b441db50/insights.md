# Factor `b441db50` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`8e5c9d38`; explore=`f567db2b`; inspirations=`59f63c06`, `ae6c6a0d`

## Why this mutation
This model blends the high-performing baseline (GTJA #181) with a new microstructure mechanism by incorporating VWAP-deviation and volume-interaction, while applying rank-normalization and decay-smoothing to curb the previously observed excessive turnover. By shifting to a linear-decay window, we increase responsiveness to recent market regimes to improve the Martin ratio and overall signal stability.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][fragile][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Integrated a relative price-to-VWAP deviation factor into the return-dispersion core and applied DECAYLINEAR to all windows.** — Moving from rigid fixed-window sums to decay-weighted windows allows the signal to prioritize more recent information, improving responsiveness to regime changes. Incorporating VWAP-deviation captures microstructure efficiency, reducing dependence on pure price returns.
2. **Added cross-sectional Rank-normalization and EMA smoothing to the final result.** — Rank-normalization stabilizes the cross-sectional distribution, while EMA smoothing reduces daily signal churn, directly addressing the high turnover penalty observed in the parent lineage.

