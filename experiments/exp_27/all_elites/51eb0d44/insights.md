# Factor `51eb0d44` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`def4d358`; explore=`2f981698`; inspirations=`6ce2197e`, `89963f7e`

## Why this mutation
The previous mechanism was a redundant style clone. I replaced it with a microstructure-inspired signal that captures the relationship between high/low price range and turnover, conditioned by USDRUB trends to add regime-awareness and improve IC.

## Insights used
- mechanism_mutation
- strategy_mutation
- risk_management

## Concrete changes from the parent
1. **Replaced the redundant high-price recency mechanism with a microstructure-based range-to-turnover ratio scaled by macro-regime indicators.** — Moving from simple price-recency to microstructure-dynamics (high/low range normalized by turnover) reduces style-crowding and captures fundamental liquidity-based anomalies. Conditioning by the USDRUB trend introduces regime-awareness.
2. **Integrated an EMA-smoothed macro filter to dynamically flip signal sign.** — By incorporating USDRUB into the cross-sectional signal calculation, the factor gains sensitivity to FX risk, which is a major driver in the MOEX environment, reducing beta exposure.

