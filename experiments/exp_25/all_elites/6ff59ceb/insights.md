# Factor `6ff59ceb` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`c9dfddf7`; explore=`80db5413`; inspirations=`9b2cbdbe`, `c4489eae`

## Why this mutation
The current alpha mechanism is stuck in a crowded momentum/volatility style cell with high turnover penalties. By shifting to overnight/intraday microstructure gaps, we target a unique anomaly that is structurally independent of standard price-trend momentum, thereby reducing style correlation and optimizing for long-term consistency.

## Insights used
- [strategy_mutation][harmful][high]
- [matrix_reinitialization][fragile][high]
- [turnover_optimization][harmful][high]

## Concrete changes from the parent
1. **Replaced price-momentum/Parkinson-volatility with an overnight-gap/intraday-reversal decomposition.** — Overnight gaps (Open vs previous Close) often capture liquidity frictions and overnight risk premia, providing a distinct source of alpha compared to trailing price-trend momentum.
2. **Applied ZSCORE-based normalization and EMA-based turnover smoothing.** — Normalization via ZSCORE across the cross-section ensures stability against outliers, while EMA smoothing reduces signal churn, directly addressing the high turnover penalty observed in the parent.

