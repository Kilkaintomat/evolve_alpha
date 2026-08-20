# Factor `bade85a6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1a05e225`; explore=`d30d3a36`; inspirations=`342dcb53`, `9333400d`

## Why this mutation
The current mechanism suffers from high turnover and style crowding, evidenced by the 0.912 style correlation. By incorporating an interaction between intra-day price range and liquidity, and applying a macro-regime filter using USDRUB trends, we diversify the mechanism away from pure reversal-momentum while stabilizing the signal.

## Insights used
- strategy_mutation[harmful][high]: The current mechanism is a style clone (style_max_corr 0.912) of standard reversal. Replace the simple reversal and Amihud ratio with a volume-weighted price-gap analysis to improve uniqueness and alpha.
- strategy_mutation[beneficial][medium]: Improve the microstructure edge by replacing simple RANK(Amihud) with an interaction between intra-day price range (High-Low/Close) and turnover to better capture liquidity-driven reversals.
- strategy_mutation[fragile][high]: The negative martin_recency (-4.865) indicates poor consistency across market regimes. Integrate a macro-filter using USDRUB or Brent trends to dampen signals during high-volatility macro regimes.

## Concrete changes from the parent
1. **Replaced simple reversal with a microstructure-friction interaction term that combines intra-day volatility (High-Low/Close) with turnover ratio.** — Simple reversal signals are prone to crowding. Interactions between liquidity (turnover) and volatility (High-Low range) help identify stocks where price moves reflect genuine microstructure frictions rather than just noise, yielding a more robust and unique alpha.
2. **Integrated a macro-regime filter that scales the signal by the sign of the 20-day USDRUB trend.** — This acts as a dampener or sign-flipper during high-volatility macro regimes, addressing the poor martin_recency and performance consistency issues by anchoring the microstructure anomaly to the broader macro environment.

