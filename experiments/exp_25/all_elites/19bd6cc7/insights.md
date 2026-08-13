# Factor `19bd6cc7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a23ea9e0`; explore=`1b347e06`; inspirations=`1e725c2a`, `0527afec`

## Why this mutation
I am replacing the saturated price-range ratio (GTJA #52) with an Amihud liquidity-based microstructure anomaly to reduce style correlation while introducing volume-price interaction as requested by the program insights. By smoothing this new signal with a 20-bar EMA, I aim to lower turnover from the current 54.5 to a more manageable regime, improving the Martin ratio fitness.

## Insights used
- [strategy_mutation][harmful][high]: The factor relies on a price-range ratio (GTJA #52) which is style-correlated (style_max_corr 0.954).
- [turnover_optimization][rigid][medium]: Signal turnover is 54.5, significantly higher than the ~10x target for slow signals.
- [mechanism_diversification][beneficial][high]: Introduce a liquidity-based mechanism (e.g., Amihud or volume-weighted price residuals) to decouple from the price-range anomaly.

## Concrete changes from the parent
1. **Replaced the saturated price-range ratio with an Amihud liquidity-pressure anomaly; specifically, calculated daily Amihud as abs(ret) / (value + 1e-9).** — This targets microstructure-based inefficiencies that are less correlated with standard momentum/range anomalies, directly addressing the high style_max_corr of the parent.
2. **Applied dynamic smoothing via 20-bar EMA to the liquidity anomaly and enforced cross-sectional RANKing.** — Reducing signal churn is essential for achieving the library target of ~10x annual turnover and improving the recency-weighted Martin ratio of the selection book.

