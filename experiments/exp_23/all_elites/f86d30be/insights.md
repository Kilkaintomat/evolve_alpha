# Factor `f86d30be` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`beb40656`; explore=`15b90b7b`; inspirations=`b0f0d55b`, `7dd1a8e7`

## Why this mutation
The current signal suffers from excessive turnover and crowding in slow-momentum regimes. By introducing a faster volatility-adjusted mean-reversion component and parameterizing the regime gates, the strategy maintains its momentum edge while improving recency sensitivity and reducing turnover.

## Insights used
- strategy_mutation
- parameter_tuning
- mechanism_design

## Concrete changes from the parent
1. **Replaced long-term mean reversion factor with a distance-to-low panic-buying metric.** — Long-term (252-day) mean reversion often crowds momentum signals. Short-term (20-day) distance-to-low captures panic behaviors which provide better diversification and recency-weighted returns.
2. **Replaced binary sigmoid liquidity gate with a linear rank-based Amihud shift.** — Binary gates discard too much information in the middle of the distribution. Rank-based scaling preserves granularity, leading to higher rank_icir.
3. **Parameterize regime gate sensitivity by trailing 252-day volatility of the factor signal.** — Fixed scalars for regime gates fail during structural regime shifts. Dynamically adjusting sensitivity to signal volatility stabilizes performance during market stress.

