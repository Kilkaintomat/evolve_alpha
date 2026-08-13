# Factor `60412476` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`91548c68`; explore=`8be3a719`; inspirations=`a1227964`, `5efe6a39`

## Why this mutation
The prior factor struggled with weak signal-to-noise and excessive turnover. I replaced the unstable macro-interaction and raw momentum with a robust decomposition of Amihud-style illiquidity-conditioned trend signals and Parkinson-range volatility, aiming to capture regime-specific microstructure alpha.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][harmful][high]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Replaced raw momentum with an Amihud-conditioned momentum signal using a 60-bar lookback for stability.** — Simple momentum often fails without liquidity context. Conditioning on Amihud illiquidity helps identify stocks where price moves are supported by structural volume frictions, improving signal reliability.
2. **Integrated Parkinson range volatility as a negative factor component.** — High volatility in liquid MOEX names often precedes drawdown phases; excluding high-volatility names from the long-only book improves the Martin ratio and provides a structural 'low-risk' bias.
3. **Applied rank-based normalization for all signal components before aggregation.** — Raw input scales are highly heterogeneous across the MOEX universe; rank-based transformation neutralizes outliers and ensures comparable contribution from disparate liquidity and price anomalies.

