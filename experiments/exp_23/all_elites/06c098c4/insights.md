# Factor `06c098c4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c91978df`; explore=`d19b26f9`; inspirations=`e6e8cf89`, `7d3c4c32`

## Why this mutation
I am introducing a 'Liquidity Shock' component by comparing 5-day and 60-day Amihud ratios to capture sudden liquidity drains, replacing the aggressive binary Amihud filter to reduce turnover and coverage loss. Simultaneously, I am softening the macro-regime adjustment by shifting from a global FX multiplier to an idiosyncratic beta-to-FX sensitivity measure, addressing the style overlap and Martin ratio issues identified in the insights.

## Insights used
- [strategy_mutation][beneficial][medium]: Explore 'volatility-of-volatility' or 'Parkinson range skew' as an alternative to simple range scaling
- [policy_bias][fragile][medium]: Use 'beta-to-FX' as a sensitivity feature instead of a global multiplier
- [threshold_tuning][fragile][medium]: Replace the hard liquid/illiquid binary filter with a smooth cross-sectional weight

## Concrete changes from the parent
1. **Replaced binary Amihud liquidity filter with a smooth cross-sectional weight (liquidity_score) derived from the ratio of short-term (5-day) to long-term (60-day) liquidity.** — Binary filters cause abrupt changes in signal coverage and turnover. A smooth liquidity score allows the signal to naturally de-weight assets experiencing liquidity drains, improving factor continuity and reducing turnover-reg costs.
2. **Introduced a local FX-beta sensitivity measure by calculating the rolling correlation of stock returns to USDRUB changes.** — Global FX multipliers assume uniform sensitivity across the cross-section. Idiosyncratic FX-beta allows the alpha to differentiate between stocks that are macro-hedges versus those that are macro-sensitive, improving regime stability and Martin ratio.
3. **Replaced simple Parkinson scaling with an integrated Parkinson-volatility-skew feature.** — Standard Parkinson range captures magnitude but misses directional stress components. Parkinson-skew better identifies regimes where price-range widening is accompanied by directional bias, enhancing signal quality during market stress.

