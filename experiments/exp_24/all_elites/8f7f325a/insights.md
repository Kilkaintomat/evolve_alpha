# Factor `8f7f325a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4f5bab79`; explore=`967f0af6`; inspirations=`94ef4e31`, `c290e23a`

## Why this mutation
The high autocorrelation and style crowding are addressed by incorporating an orthogonal macro-tilt (USDRUB trend) and a volatility-cap mechanism to reduce tail-risk (Martin ratio). This preserves the proven residual-return/liquidity interaction while introducing new information sources to diversify the signal.

## Insights used
- strategy_mutation [harmful] [high]
- mechanism_discovery [beneficial] [high]
- strategy_mutation [fragile] [high]
- threshold_tuning [beneficial] [medium]

## Concrete changes from the parent
1. **Incorporated a macro-sensitive term using the 20-day trend of USDRUB to modulate the alpha factor.** — Adding FX-based macro-conditioning introduces an orthogonal information source, reducing style crowding and improving signal distinctiveness versus pure price-volume momentum.
2. **Applied a volatility-based capping mechanism using the inverse of the 252-day Parkinson range.** — Scaling by the long-term Parkinson range penalizes stocks with extreme trailing volatility, which helps manage tail risk and improve the Martin ratio.
3. **Reduced EMA smoothing window from 10 to 8 bars.** — Decreasing the smoothing window improves signaling agility and responsiveness to immediate market changes, addressing the high-persistence/high-churn trade-off.

