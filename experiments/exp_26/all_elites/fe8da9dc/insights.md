# Factor `fe8da9dc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c8c6f878`; explore=`2f316d76`; inspirations=`cca90676`, `08fe2606`

## Why this mutation
I am introducing a robust 'volatility-damped microstructure factor' that combines intraday VWAP pressure with a more stable, rank-based volatility adjustment to minimize signal churn. By utilizing a non-linear normalization for ADV and a shorter, more responsive decay horizon, I expect to lower turnover costs while improving the signal's information horizon.

## Insights used
- [strategy_mutation][beneficial][high]: Current signal turnover (34.7) is inefficient; the autocorrelation 0.945 suggests slow decay.
- [strategy_mutation][fragile][medium]: The liquidity conditioning liq_norm = turnover / TS_MEAN(vol, 120) is too linear. Introduce a non-linear transform (e.g., LOG) to better capture outlier liquidity regime impacts.
- [strategy_mutation][beneficial][high]: Martin_recency is poor (-3.016). Add a Parkinson range-based volatility term (high/low) to the signal construction to better penalize names with high tail risk during drawdown periods.

## Concrete changes from the parent
1. **Implemented a non-linear liquidity normalization using LOG(1 + turnover / rolling_mean_vol) and replaced fixed decay with a dynamic, shorter window.** — Linear volume conditioning is prone to distortion by extreme liquidity outliers. Logarithmic scaling compresses these outliers, ensuring the signal remains stable in high-volume regimes, while shorter decay windows improve responsiveness.
2. **Integrated a Parkinson-based volatility dampener calculated as 1 / (1 + RANK(rolling_range)).** — Standard volatility measures (std) are often noisy. Using the Parkinson range (High/Low) provides a cleaner proxy for intraday tail risk, which penalizes high-risk names and improves the factor's Martin ratio and overall risk-adjusted performance.

