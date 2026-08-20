# Factor `ee0d6d8c` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e72c392b`; explore=`d35bbcb6`; inspirations=`af7c81a8`, `b33ba2bc`

## Why this mutation
I am replacing the redundant volatility-based mechanism (style_max_corr 0.984) with a microstructure-informed price-volume interplay. By incorporating Amihud liquidity and volume-weighted relative price position, the factor focuses on market-impact and flow-based reversal, reducing crowding and improving stock-specific skill.

## Insights used
- strategy_mutation
- mechanism_reinitialization
- policy_bias_optimization

## Concrete changes from the parent
1. **Implemented a microstructure-aware signal combining price-volume flow with liquidity-adjusted normalization.** — Moving away from simple TS_STD of value, this approach leverages price-volume interaction (C vs VWAP) and liquidity-scaling to identify reversal opportunities distinct from canonical style factors, reducing redundant correlation and improving fitness.
2. **Introduced liquidity-based filtering using volume turnover to control signal quality.** — By normalizing price deviations by the daily turnover ratio, the signal effectively weights flows by liquidity, ensuring the alpha is generated from actionable regime shifts in high-conviction names.

