# Factor `d8d00e54` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`9dad1680`; explore=`191cfc9d`; inspirations=`407b1085`, `f2cc12a9`

## Why this mutation
The previous mechanism suffered from high turnover and poor regime adaptation. This reinforcement replaces outdated volatility dampening with a liquidity-shock component and uses non-linear interaction between trend and microstructure to better isolate alpha.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [policy_bias_optimization][rigid][medium]

## Concrete changes from the parent
1. **Introduced liquidity shock component (turnover / median turnover).** — Adding a liquidity regime factor helps filter out stocks with transient volume spikes and provides a more robust signal than pure price-based indicators.
2. **Replaced additive signal combination with non-linear interaction for trend and microstructure.** — Multiplying the trend component by the VWAP pressure signal ensures that the reversal signal is only active when the trend is of lower conviction, improving the RankIC.
3. **Shortened the trend lookback to 21 days.** — A 63-day trend window is too slow for MOEX; a 21-day window aligns better with the tactical nature of microstructure reversals.

