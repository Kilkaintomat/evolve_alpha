# Factor `0e3c93d5` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`1870ab1e`; explore=`40f9c22a`; inspirations=`bad8bbe5`, `8905b1ba`

## Why this mutation
The current factor suffers from high turnover and inconsistent performance (martin_recency) due to static 120-day lookbacks and a simple linear blend. I introduced non-linear interactions between liquidity shocks and volatility regimes, extended lookbacks to 252 days for structural stability, and incorporated a dynamic regime-switching mechanism to improve performance consistency across market phases.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][beneficial][medium]
- [strategy_mutation][fragile][high]

## Concrete changes from the parent
1. **Extended lookback windows from 120 days to 252 days and introduced volatility-weighted liquidity adjustments.** — Extending lookbacks stabilizes the signal and reduces turnover; weighting liquidity shocks by local volatility ensures risk-adjusted exposure across regimes.
2. **Implemented a non-linear interaction term between liq_shock and the vol_dampener.** — Multiplying liquidity friction metrics by dynamic volatility dampeners forces the factor to penalize illiquidity more heavily during high-volatility regimes where execution costs and risks are compounded.
3. **Reduced the weight of the gap_signal and increased the weight of the trend component.** — The gap_signal is often noisy; de-emphasizing it while focusing on the beta-neutral trend improves the signal-to-noise ratio and enhances RankIC.

