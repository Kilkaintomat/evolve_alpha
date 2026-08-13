# Factor `b51463ef` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b08b95a3`; explore=`58311449`; inspirations=`0195e4f0`, `f7fa82e9`

## Why this mutation
The signal autocorrelation of 0.994 is too high, leading to inefficient turnover. I am introducing a rank-autocorrelation penalty to dampen holding churn, leveraging the liquid market data to improve independent library weight, and replacing the volatility dampener with a robust range-based normalization.

## Insights used
- [strategy_mutation][harmful][high]
- [microstructure_tuning][beneficial][medium]
- [performance_decay][fragile][high]

## Concrete changes from the parent
1. **Introduced a rank-autocorrelation penalty term by subtracting a 5-day moving correlation of the factor values from the signal.** — This directly targets the high signal turnover and autocorrelation seen in the parent, forcing the signal to be more mean-reverting and less prone to slow-moving, crowded momentum paths.
2. **Replaced (c-vwap)/c microstructure with a normalized range measure: (c-low)/(high-low).** — This measure is more stable across different volatility regimes and less prone to distortion during large price gaps, helping to smooth the signal and improve rank_icir.
3. **Swapped 20-day std-based vol-of-vol dampener for a simpler, cross-sectional range-based stability factor.** — The std-based dampener was too sensitive to noise; a cross-sectional daily rank of the Parkinson range provides a more robust and less sensitive way to penalize high-volatility, lower-quality price paths.

