# Factor `ed9ef467` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3d36699e`; explore=`3ba57ceb`; inspirations=`48bf0958`, `79743b89`

## Why this mutation
The current factor suffers from high signal turnover (135.6) and inconsistent risk-adjusted performance (Martin recency -2.353). I am introducing a multi-scale trend component and a sharper liquidity-shock filter to balance the existing microstructure reversion, aiming to reduce churn and improve persistence.

## Insights used
- [turnover_reduction][harmful][high]
- [strategy_mutation][beneficial][high]
- [threshold_tuning][rigid][low]

## Concrete changes from the parent
1. **Introduced multi-scale momentum blending (60d and 120d).** — Combining two trend horizons stabilizes the factor response across varying market regimes and reduces the reliance on a single, potentially noisy, long-term trend window.
2. **Implemented an Amihud-shock liquidity filter.** — Liquidity shocks act as a proxy for institutional exit pressure, providing a structural signal that complements price-based momentum and microstructure reversion.
3. **Increased EMA persistence window to 20 days.** — Lengthening the signal smoothing reduces daily churn and aligns with the observed 40-bar information decay horizon, directly lowering the turnover regularizer penalty.

