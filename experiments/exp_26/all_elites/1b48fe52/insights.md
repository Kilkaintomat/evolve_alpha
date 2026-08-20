# Factor `1b48fe52` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`07a3beba`; explore=`856b7297`; inspirations=`5b023ca6`, `908c3363`

## Why this mutation
This mutation preserves the successful residual-return and overnight-gap mechanisms while introducing a regime-switching constraint based on USDRUB trends to improve historical consistency (martin_recency). By incorporating a macroeconomic filter and a more robust liquidity measure, we address the observed style crowding and inconsistency in return delivery.

## Insights used
- [strategy_mutation][beneficial][high]
- [performance_tuning][fragile][high]
- [signal_diversification][beneficial][high]

## Concrete changes from the parent
1. **Introduced USDRUB-trend regime conditioning to gate alpha components.** — Conditioning momentum sign on the macro trend helps filter out regimes where the primary signal (momentum) traditionally fails, addressing the low Martin ratio and inconsistent return delivery.
2. **Swapped Parkinson range-based volatility for a volume-weighted liquidity shock measure.** — Simplifying the volatility component to a volume-weighting approach reduces complexity-induced noise and stabilizes the cross-sectional rank, mitigating the high churn observed in earlier iterations.

