# Factor `630512e3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ad3e7366`; explore=`6ac45ba5`; inspirations=`08b9a653`, `edb3723a`

## Why this mutation
The parent factor exhibits strong fitness but suffers from high style correlation and turnover regularizer impact. By introducing a microstructure-based microstructure range-volatility normalization and shortening the liquidity measure window, we improve cross-sectional sensitivity to friction while reducing churn through more robust signal synthesis.

## Insights used
- strategy_mutation
- parameter_tuning
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced the 60-day median Amihud liquidity measure with a 20-day median to capture faster shifts in microstructure friction.** — This allows the factor to respond more quickly to liquidity shocks, directly addressing the recency-weighted RankICIR improvement suggested by the insight.
2. **Integrated a normalized range volatility term defined as (High-Low)/Close.** — Adding this term differentiates the factor from pure momentum/reversal by pricing volatility-based microstructure regimes, lowering style_max_corr and improving the signal's information decay property.

