# Factor `63e56bc4` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`9f6deabd`; explore=`d0e6430b`; inspirations=`4adcf804`, `c685422c`

## Why this mutation
The original trend-following momentum factors suffer from high style correlation and excessive turnover. I replaced the slow price-slope mechanism with a high-frequency microstructure anomaly that measures the divergence between daily close and volume-weighted average price (VWAP), normalized by volatility, to capture mean-reverting liquidity shocks rather than long-term trends.

## Insights used
- [mechanism_mutation][beneficial][high]
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][rigid][medium]

## Concrete changes from the parent
1. **Replaced price-slope trend measure with a VWAP-based microstructure divergence signal; specifically the ratio of (close - vwap) to the trailing 20-bar volatility of returns.** — Moving away from price-slope reduces reliance on slow-moving momentum, which is currently a crowded niche (high style_max_corr). This microstructure approach targets intraday liquidity pressure, leading to faster signal decay and potentially lower factor autocorrelation.
2. **Integrated volatility-based scaling of the price-volume anomaly.** — Scaling the signal by volatility (normalized by 20-bar realized vol) ensures that the cross-sectional ranking is not dominated by idiosyncratic return noise, improving the stability of the RankIC.

