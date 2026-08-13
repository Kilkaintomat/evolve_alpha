# Factor `e2d4d08a` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`b0bd85d0`; explore=`1c9447fc`; inspirations=`13fd886f`, `435ad55b`

## Why this mutation
I am combining the microstructure pressure signal from Parent 2 with the volatility-normalization and turnover-smoothing strategies identified as beneficial in the insights. By normalizing the VWAP pressure by a rolling volatility measure and adding EMA smoothing, I expect to dampen the excessive signal turnover identified in the lineage while maintaining unique alpha capture.

## Insights used
- [turnover_optimization][harmful][medium]
- [mechanism_diversification][fragile][high]
- [turnover_regularization][beneficial][high]

## Concrete changes from the parent
1. **Incorporated a volatility-normalized price-pressure signal.** — Normalizing the pressure (Close/VWAP - 1) by rolling volatility (TS_STD) scales the signal across regimes and reduces the influence of extreme price movements, which is key for stability.
2. **Applied EMA smoothing to the final alpha factor.** — Applying a 10-day EMA to the signal before ranking reduces daily rank volatility and transaction costs, directly addressing the high turnover penalty observed in previous iterations.

