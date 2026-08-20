# Factor `00c19482` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`1b347e06`; explore=`ed33b50a`; inspirations=`1e725c2a`, `e44ff79b`

## Why this mutation
I am refining the momentum-liquidity interaction model by switching from a turnover-based weight to a VWAP-deviation pressure mechanism, which captures microstructure exhaustion more reliably than simple turnover ratios. I also introduce beta-neutralization to strip away market-beta noise, directly addressing the negative ICIR and RankIC observed in the previous generation.

## Insights used
- [strategy_mutation][harmful][high]: The factor relies on a price-range ratio (GTJA #52) which is style-correlated (style_max_corr 0.954).
- [strategy_mutation][harmful][high]: The indicator fails to capture residual return (ICIR -0.018). Introduce a beta-neutralization step.
- [mechanism_diversification][beneficial][high]: Introduce a liquidity-based mechanism (e.g., VWAP price residuals) to decouple from the price-range anomaly.

## Concrete changes from the parent
1. **Replaced simple volume-turnover weights with a VWAP-close deviation pressure metric, calculated as (vwap - close) / vwap.** — VWAP deviations represent established microstructure exhaustion signals that are generally more predictive and less noisy than simple turnover ratios, helping to reduce style correlation with standard momentum factors.
2. **Added a beta-neutralization layer by subtracting the lagged market return scaled by rolling 250-bar beta estimates.** — Residualization removes market-beta bias, which is essential to isolate stock-specific alpha and improve the beta-neutral book (B2) performance metrics.

