# Factor `a5c24f59` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`77a86814`; explore=`90b6f0ab`; inspirations=`8a49ffde`, `b5a081c4`

## Why this mutation
The parent factor suffered from excessive turnover (96.0) and weak RankIC due to high-frequency sensitivity. By replacing the 3-day window with a 20-day regression-residual mechanism and incorporating liquidity-conditioned volatility scaling, we dampen noisy price-volume dynamics and align the information horizon with more persistent microstructure anomalies.

## Insights used
- [turnover_optimization]
- [mechanism_diversification]
- [strategy_mutation]

## Concrete changes from the parent
1. **Transition from direct correlation to a 20-day regression-residual mechanism.** — Regression-based signals effectively isolate the idiosyncratic component of price-volume dynamics, removing the market-wide correlation bias that plagued the 3-day parent model.
2. **Incorporate liquidity-weighted volatility scaling using a 20-day rolling window.** — Scaling by rolling liquidity measures (turnover) penalizes transient volume anomalies, preventing them from dominating the cross-sectional ranking and reducing signal churn.

